import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from pathlib import Path
from artifact_delivery import Artifact, Receipt, Metadata, DeliveryBlocked, DefiniteWriteFailure, deliver

class Mock:
    def __init__(self, mode="", **changes):
        self.mode, self.changes, self.writes = mode, changes, 0
    def save(self, path, artifact):
        self.writes += 1
        if self.mode in ("quota", "unavailable", "failed"):
            raise DefiniteWriteFailure(self.mode)
        if self.mode == "uncertain":
            raise TimeoutError()
        self.data, self.artifact = path.read_bytes(), artifact
        return Receipt("id", "https://example.invalid/files/id")
    def inspect(self, receipt):
        a = self.artifact
        return replace(Metadata("id", "id", a.name, a.size, a.mime, True, True, True, True), **self.changes)
    def retrieve(self, receipt):
        if self.mode == "missing":
            raise FileNotFoundError()
        yield b"wrong" if self.mode == "mismatch" else self.data

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "report.txt"
        self.path.write_bytes(b"expected")
    def tearDown(self):
        self.tmp.cleanup()
    def run_delivery(self, providers, path=None, name="report.txt"):
        return deliver(path or self.path, name, "text/plain",
                       lambda p, m: p.suffix == ".txt" and p.read_bytes() == b"expected",
                       providers)
    def blocked(self, provider):
        with self.assertRaises(DeliveryBlocked):
            self.run_delivery([provider])
    def test_ok(self):
        self.assertEqual(self.run_delivery([Mock()]).object_id, "id")
    def test_file_not_found(self):
        self.path.unlink()
        self.blocked(Mock())
    def test_wrong_name(self):
        with self.assertRaises(DeliveryBlocked):
            self.run_delivery([Mock()], name="other.txt")
    def test_invalid_extension(self):
        p = self.path.with_suffix(".pdf")
        p.write_bytes(b"expected")
        with self.assertRaises(DeliveryBlocked):
            self.run_delivery([Mock()], p, p.name)
    def test_empty(self):
        self.path.write_bytes(b"")
        self.blocked(Mock())
    def test_corrupt(self):
        self.path.write_bytes(b"corrupt")
        self.blocked(Mock())
    def test_expired(self):
        self.blocked(Mock(expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)))
    def test_temporary(self):
        self.blocked(Mock(durable=False))
    def test_unauthorized(self):
        self.blocked(Mock(recipient_authorized=False))
    def test_visibility_unknown(self):
        self.blocked(Mock(visibility_verified=False))
    def test_unstable_signed_link(self):
        self.blocked(Mock(stable_link_verified=False))
    def test_extensionless_valid(self):
        p = self.path.with_name("LICENSE")
        p.write_bytes(b"expected")
        self.assertEqual(deliver(p, p.name, "text/plain", lambda f, m: f.read_bytes() == b"expected", [Mock()]).object_id, "id")
    def test_wrong_target(self):
        self.blocked(Mock(link_object_id="other"))
    def test_wrong_metadata(self):
        self.blocked(Mock(name="other.txt"))
    def test_checksum_mismatch(self):
        self.blocked(Mock("mismatch"))
    def test_retrieval_missing(self):
        self.blocked(Mock("missing"))
    def test_quota_fallback(self):
        fallback = Mock()
        self.run_delivery([Mock("quota"), fallback])
        self.assertEqual(fallback.writes, 1)
    def test_provider_unavailable(self):
        self.blocked(Mock("unavailable"))
    def test_failed_upload(self):
        self.blocked(Mock("failed"))
    def test_uncertain_no_duplicate(self):
        fallback = Mock()
        with self.assertRaises(DeliveryBlocked):
            self.run_delivery([Mock("uncertain"), fallback])
        self.assertEqual(fallback.writes, 0)
    def test_completed_write_bad_readback_no_duplicate(self):
        fallback = Mock()
        with self.assertRaises(DeliveryBlocked):
            self.run_delivery([Mock("mismatch"), fallback])
        self.assertEqual(fallback.writes, 0)

if __name__ == "__main__":
    unittest.main()
