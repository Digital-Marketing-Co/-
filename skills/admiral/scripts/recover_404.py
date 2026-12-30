"""Bounded Function resource recovery using the existing canonical registry."""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Protocol

_ACTIVE = ContextVar("admiral_recovery_active", default=False)
_SHARED = Path(__file__).resolve().parents[2] / "qa-universal/scripts/adaptive_initializer.py"
_spec = spec_from_file_location("admiral_shared_initializer", _SHARED)
_shared = module_from_spec(_spec)
_spec.loader.exec_module(_shared)


@dataclass(frozen=True)
class Incident:
    identifier: str
    requested_path: str
    status: int = 404


@dataclass(frozen=True)
class Evidence:
    status: str
    revision: str
    reference: str


@dataclass(frozen=True)
class Resource:
    status: int
    path: str
    revision: str
    body: bytes = b""


class Adapter(Protocol):
    def current_revision(self) -> str: ...
    def cancelled(self) -> bool: ...
    def authorize(self, path: str, revision: str) -> bool: ...
    def karma(self, incident: Incident, revision: str) -> Evidence: ...
    def fetch(self, path: str, revision: str) -> Resource: ...
    def dependencies(self, name: str, revision: str) -> Evidence: ...
    def history(self, identifier: str, revision: str) -> Evidence: ...


def _pass(value, revision):
    return (isinstance(value, Evidence) and value.status == "PASS"
            and value.revision == revision and isinstance(value.reference, str)
            and bool(value.reference.strip()))


def _path_record(catalog, path):
    matches = [record for group in ("functions", "engines")
               for record in catalog[group].values() if record["path"] == path]
    if len(matches) != 1:
        raise ValueError("missing or ambiguous resource record")
    record = matches[0]
    # Returned paths come only from the reviewed canonical registry, never incident text.
    parts = Path(path).parts
    if (not isinstance(path, str) or path.startswith("/") or "\\" in path
            or ".." in parts or not parts or parts[0] not in ("skills", "engines")):
        raise ValueError("unsafe resource path")
    return record


def recover_functions(incidents, catalog, revision, adapter: Adapter, *,
                      max_incidents=128, max_reads=512):
    """Read-only recovery; W owns repairs and Complete owns terminal certification."""
    if (type(max_incidents) is not int or not 1 <= max_incidents <= 1024
            or type(max_reads) is not int or not 1 <= max_reads <= 4096):
        raise ValueError("invalid inventory bounds")
    if not isinstance(incidents, (tuple, list)) or not 0 < len(incidents) <= max_incidents:
        raise ValueError("empty or oversized incident inventory")
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("revision required")
    if _ACTIVE.get():
        raise ValueError("recursive recovery invocation")
    token = _ACTIVE.set(True)
    results, cache = [], {}

    def stable():
        return adapter.cancelled() is False and adapter.current_revision() == revision

    def read(path):
        if not stable():
            return "REVISION_CHANGED_OR_CANCELLED"
        if adapter.authorize(path, revision) is not True:
            return "AUTHORIZATION_BLOCKED"
        record = _path_record(catalog, path)
        if path not in cache:
            if len(cache) >= max_reads:
                return "READ_BUDGET_EXHAUSTED"
            cache[path] = adapter.fetch(path, revision)
        response = cache[path]
        if not isinstance(response, Resource) or response.revision != revision or response.path != path:
            return "STALE_OR_MISMATCHED_RESOURCE"
        if response.status in (401, 403):
            return "ACCESS_BLOCKED"
        if response.status == 404:
            return "CANONICAL_RESOURCE_UNAVAILABLE"
        if response.status != 200:
            return "PROVIDER_UNAVAILABLE"
        if not isinstance(response.body, bytes) or sha256(response.body).hexdigest() != record["sha256"]:
            return "CONTENT_INTEGRITY_FAILED"
        return None

    try:
        for index, incident in enumerate(incidents):
            row = {"index": index, "status": "BLOCKED"}
            results.append(row)
            if not stable():
                row["reason"] = "REVISION_CHANGED_OR_CANCELLED"
                continue
            if not isinstance(incident, Incident) or incident.status != 404:
                row["reason"] = "NOT_A_404_INCIDENT"
                continue
            if not _pass(adapter.karma(incident, revision), revision):
                row["reason"] = "KARMA_BLOCKED"
                continue
            try:
                resolved = _shared.resolve(incident.identifier, catalog)
            except ValueError:
                row["reason"] = "INVALID_IDENTIFIER"
                continue
            if resolved["status"] != "RESOLVED":
                # History evidence is advisory. It cannot grant access or prove absence.
                if resolved["status"] == "NOT_AVAILABLE" and stable():
                    row["history_reviewed"] = _pass(adapter.history(incident.identifier, revision), revision)
                row["reason"] = "UNRESOLVED_IDENTIFIER"
                continue
            paths = list(dict.fromkeys([resolved["path"], *resolved["references"],
                                        *([resolved["engine"]] if resolved["engine"] else [])]))
            row.update(name=resolved["name"], path=resolved["path"])
            reason = None
            for path in paths:
                reason = read(path)
                if reason:
                    break
            if reason:
                row["reason"] = reason
                continue
            if not stable():
                row["reason"] = "REVISION_CHANGED_OR_CANCELLED"
                continue
            if not _pass(adapter.dependencies(resolved["name"], revision), revision):
                row["reason"] = "DEPENDENCY_EVIDENCE_BLOCKED"
                continue
            row.update(status="RECOVERED", reason=("CANONICAL_PATH_CORRECTED"
                       if incident.requested_path != resolved["path"] else "RESOURCE_RETRIEVED"))
        if not stable():
            for row in results:
                row.update(status="BLOCKED", reason="REVISION_CHANGED_OR_CANCELLED")
        return {"revision": revision, "status": "RECOVERED" if all(
                row["status"] == "RECOVERED" for row in results) else "BLOCKED",
                "results": results, "unique_reads": len(cache)}
    except Exception:
        # The adapter's exception may contain private provider information.
        for row in results:
            row.update(status="BLOCKED", reason="ADAPTER_OR_CATALOG_FAILURE")
        for index in range(len(results), len(incidents)):
            results.append({"index": index, "status": "BLOCKED", "reason": "ADAPTER_OR_CATALOG_FAILURE"})
        return {"revision": revision, "status": "BLOCKED", "results": results,
                "unique_reads": len(cache)}
    finally:
        _ACTIVE.reset(token)
