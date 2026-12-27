"""Fail-closed artifact delivery guard; adapters own authorized provider operations."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from typing import Callable, Iterable, Protocol

class DeliveryBlocked(RuntimeError):
    """No verified delivery; do not issue a success claim."""
class DefiniteWriteFailure(DeliveryBlocked):
    """Provider confirms no completed object; authorized fallback is permitted."""

@dataclass(frozen=True)
class Artifact:
    name: str
    size: int
    mime: str
    digest: str

@dataclass(frozen=True)
class Receipt:
    object_id: str
    url: str

@dataclass(frozen=True)
class Metadata:
    object_id: str
    link_object_id: str
    name: str
    size: int
    mime: str
    durable: bool
    recipient_authorized: bool
    visibility_verified: bool
    stable_link_verified: bool
    expires_at: datetime | None = None

class Provider(Protocol):
    def save(self, path: Path, artifact: Artifact) -> Receipt: ...
    def inspect(self, receipt: Receipt) -> Metadata: ...
    def retrieve(self, receipt: Receipt) -> Iterable[bytes]: ...

def digest_chunks(chunks: Iterable[bytes]) -> tuple[int, str]:
    h = sha256()
    size = 0
    for chunk in chunks:
        if not isinstance(chunk, bytes):
            raise DeliveryBlocked("invalid readback chunk")
        h.update(chunk)
        size += len(chunk)
    return size, h.hexdigest()

def file_digest(path: Path) -> tuple[int, str]:
    with path.open("rb") as file:
        return digest_chunks(iter(lambda: file.read(1024 * 1024), b""))

def capture(path: Path, name: str, mime: str,
            validate: Callable[[Path, str], bool]) -> Artifact:
    path = Path(path)
    if path.name != name or not path.is_file() or path.is_symlink():
        raise DeliveryBlocked("missing or incorrect source")
    if not mime or not validate(path, mime):
        raise DeliveryBlocked("format or content validation failed")
    size, digest = file_digest(path)
    if not size:
        raise DeliveryBlocked("empty artifact")
    return Artifact(name, size, mime, digest)

def verify(provider: Provider, artifact: Artifact, receipt: Receipt) -> None:
    if not receipt.object_id or not receipt.url:
        raise DeliveryBlocked("missing provider receipt")
    url = urlsplit(receipt.url)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise DeliveryBlocked("invalid delivery URL")
    meta = provider.inspect(receipt)
    if (meta.object_id != receipt.object_id or meta.link_object_id != receipt.object_id
        or (meta.name, meta.size, meta.mime) != (artifact.name, artifact.size, artifact.mime)):
        raise DeliveryBlocked("incorrect linked object or metadata")
    if not (meta.durable is True and meta.recipient_authorized is True
            and meta.visibility_verified is True and meta.stable_link_verified is True):
        raise DeliveryBlocked("persistence or access not verified")
    if meta.expires_at is not None:
        if meta.expires_at.tzinfo is None or meta.expires_at <= datetime.now(timezone.utc):
            raise DeliveryBlocked("expired or ambiguous link expiry")
    if digest_chunks(provider.retrieve(receipt)) != (artifact.size, artifact.digest):
        raise DeliveryBlocked("retrieved bytes differ from source")

def deliver(path: Path, name: str, mime: str,
            validate: Callable[[Path, str], bool],
            authorized_providers: Iterable[Provider]) -> Receipt:
    """Return a receipt only after verified readback; only definite failed writes fall back."""
    artifact = capture(path, name, mime, validate)
    for provider in authorized_providers:
        try:
            receipt = provider.save(Path(path), artifact)
        except DefiniteWriteFailure:
            continue
        except Exception as error:
            raise DeliveryBlocked("write outcome uncertain; stop before retry") from error
        try:
            verify(provider, artifact, receipt)
            if file_digest(Path(path)) != (artifact.size, artifact.digest):
                raise DeliveryBlocked("source changed during delivery")
        except DeliveryBlocked:
            raise
        except Exception as error:
            raise DeliveryBlocked("readback or metadata unavailable") from error
        return receipt
    raise DeliveryBlocked("no authorized provider completed a verified write")
