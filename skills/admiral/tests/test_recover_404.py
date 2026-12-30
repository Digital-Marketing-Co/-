import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from recover_404 import Evidence, Incident, Resource, recover_functions, _shared


class Host:
    def __init__(self, root):
        self.root = root
        self.revision = "fixture-revision"
        self.reads = []
        self.allow = True
        self.karma_status = "PASS"
        self.dependency_status = "PASS"
        self.response_status = 200
        self.wrong_bytes = False
        self.wrong_revision = False
        self.wrong_path = False
        self.cancel = False
        self.drift = False
        self.history_calls = 0

    def current_revision(self):
        return "changed" if self.drift and self.reads else self.revision

    def cancelled(self):
        return self.cancel

    def authorize(self, path, revision):
        return self.allow

    def karma(self, incident, revision):
        return Evidence(self.karma_status, revision, "test-karma")

    def fetch(self, path, revision):
        self.reads.append(path)
        body = b"wrong" if self.wrong_bytes else (self.root / path).read_bytes()
        return Resource(self.response_status, "wrong" if self.wrong_path else path,
                        "wrong" if self.wrong_revision else revision, body)

    def dependencies(self, name, revision):
        return Evidence(self.dependency_status, revision, "test-dependencies")

    def history(self, identifier, revision):
        self.history_calls += 1
        return Evidence("PASS", revision, "synthetic history review")


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("Complete", "admiral", "work", "perfect", "4629"):
            path = self.root / "skills" / name / "SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(f"---\nname: {name}\ndescription: fixture\n---\n", encoding="utf-8")
        self.catalog = _shared.registry(self.root)
        self.host = Host(self.root)

    def run_recovery(self, *incidents, **kwargs):
        return recover_functions(incidents or (Incident("complete100", "skills/complete100/SKILL.md"),),
                                 self.catalog, self.host.revision, self.host, **kwargs)

    def reason(self):
        return self.run_recovery()["results"][0]["reason"]

    def test_alias_exact_case(self):
        r = self.run_recovery(Incident("@CoMpLeTe100", "skills/complete100/SKILL.md"))
        self.assertEqual(r["status"], "RECOVERED")
        self.assertEqual(r["results"][0]["path"], "skills/Complete/SKILL.md")
        self.assertEqual(self.host.reads, ["skills/Complete/SKILL.md"])

    def test_known_definition(self):
        self.assertEqual(self.run_recovery(Incident("/ADMIRAL", "skills/ADMIRAL/SKILL.md"))["status"], "RECOVERED")

    def test_shared_alias_no_duplicate_read(self):
        r = self.run_recovery(Incident("C", "x"), Incident("complete100", "y"))
        self.assertEqual((r["status"], r["unique_reads"]), ("RECOVERED", 1))

    def test_unknown_history(self):
        r = self.run_recovery(Incident("unknown", "x"))
        self.assertEqual(r["results"][0]["reason"], "UNRESOLVED_IDENTIFIER")
        self.assertTrue(r["results"][0]["history_reviewed"])
        self.assertEqual(self.host.history_calls, 1)
        self.assertEqual(self.host.reads, [])

    def test_authorization(self):
        self.host.allow = False
        self.assertEqual(self.reason(), "AUTHORIZATION_BLOCKED")
        self.assertEqual(self.host.reads, [])

    def test_karma(self):
        self.host.karma_status = "BLOCKED"
        self.assertEqual(self.reason(), "KARMA_BLOCKED")
        self.assertEqual(self.host.reads, [])

    def test_access_denied(self):
        self.host.response_status = 403
        self.assertEqual(self.reason(), "ACCESS_BLOCKED")

    def test_persistent_404(self):
        self.host.response_status = 404
        self.assertEqual(self.reason(), "CANONICAL_RESOURCE_UNAVAILABLE")
        self.assertEqual(len(self.host.reads), 1)

    def test_digest(self):
        self.host.wrong_bytes = True
        self.assertEqual(self.reason(), "CONTENT_INTEGRITY_FAILED")

    def test_dependencies(self):
        self.host.dependency_status = "FAIL"
        self.assertEqual(self.reason(), "DEPENDENCY_EVIDENCE_BLOCKED")

    def test_stale_revision(self):
        self.host.wrong_revision = True
        self.assertEqual(self.reason(), "STALE_OR_MISMATCHED_RESOURCE")

    def test_mismatched_path(self):
        self.host.wrong_path = True
        self.assertEqual(self.reason(), "STALE_OR_MISMATCHED_RESOURCE")

    def test_cancelled(self):
        self.host.cancel = True
        self.assertEqual(self.reason(), "REVISION_CHANGED_OR_CANCELLED")
        self.assertEqual(self.host.reads, [])

    def test_revision_drift_invalidates(self):
        self.host.drift = True
        self.assertEqual(self.reason(), "REVISION_CHANGED_OR_CANCELLED")

    def test_read_budget(self):
        r = self.run_recovery(Incident("complete100", "x"), Incident("admiral", "y"), max_reads=1)
        self.assertEqual(r["results"][1]["reason"], "READ_BUDGET_EXHAUSTED")
        self.assertEqual(r["unique_reads"], 1)

    def test_non_404(self):
        r = self.run_recovery(Incident("complete100", "x", 403))
        self.assertEqual(r["results"][0]["reason"], "NOT_A_404_INCIDENT")
        self.assertEqual(self.host.reads, [])

    def test_companion_reads(self):
        r = self.run_recovery(Incident("perfect", "x"))
        self.assertEqual(r["status"], "RECOVERED")
        self.assertEqual(self.host.reads, ["skills/perfect/SKILL.md", "skills/4629/SKILL.md"])

    def test_invalid_identifier(self):
        r = self.run_recovery(Incident("../secret", "x"))
        self.assertEqual(r["results"][0]["reason"], "INVALID_IDENTIFIER")
        self.assertEqual(self.host.reads, [])

    def test_bounds(self):
        with self.assertRaises(ValueError):
            self.run_recovery(max_reads=0)

    def test_exception_redacted(self):
        def fail(*args):
            raise RuntimeError("private fixture")
        self.host.fetch = fail
        r = self.run_recovery()
        self.assertEqual(r["status"], "BLOCKED")
        self.assertNotIn("private fixture", str(r))


if __name__ == "__main__":
    unittest.main()
