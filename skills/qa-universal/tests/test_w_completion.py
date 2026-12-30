"""Regression tests for the W orchestration and actual shared routing/verifier."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/work/scripts"))
sys.path.insert(0, str(ROOT / "skills/qa-universal/scripts"))
import adaptive_initializer as ai
from completion_gates import Gate, Snapshot, Evidence, run_w


class Host:
    def __init__(self, gates=(Gate("build"), Gate("release", ("build",)))):
        self.gates = gates
        self.revision = "r0"
        self.fixed = set()
        self.trace = []
        self.denied = set()
        self.fail = set()
        self.block = set()
        self.change = None
        self.stale = False
        self.stop = False
        self.bad_reviews = False

    def discover(self):
        return Snapshot(self.revision, self.gates)

    def authorize(self, gate):
        return gate.id not in self.denied

    def cancelled(self):
        return self.stop

    def complete100(self, gate, revision):
        self.trace.append(("COMPLETE100", gate.id, revision))
        return Evidence("PASS" if gate.id in self.fixed else "FAIL",
                        "stale" if self.stale else revision, "fixture check")

    def fixall(self, gate, assessment):
        self.trace.append(("FixAll", gate.id, assessment.revision))
        if gate.id in self.block:
            return Evidence("BLOCKED", self.revision, "fixture blocker")
        if gate.id in self.fail:
            return Evidence("FAIL", self.revision, "fixture failed repair")
        if gate.id not in self.fixed:
            self.fixed.add(gate.id)
            self.revision = f"r{int(self.revision[1:])+1}"
        if self.change:
            self.change(self, gate)
        return Evidence("PASS", self.revision, "fixture repair")

    def reviews(self, revision):
        checks = {name: {"status": "PASS", "evidence": "fixture independently checked"}
                  for name in (*ai.HARD_GATES, "functional_qa", "visual_qa", *ai.KARMA_DIMENSIONS)}
        return [{"review_id": str(i), "revision": "old" if self.bad_reviews else revision,
                 "gates": checks} for i in (1, 2)]


class WTests(unittest.TestCase):
    def test_aliases_use_shared_router_and_keep_payload(self):
        catalog = ai.registry(ROOT)
        for value in ("W", "w", "/W", "/w", "@W", "@w", "Work", "/wOrK", "@WoRk"):
            with self.subTest(value=value):
                self.assertEqual(ai.resolve(value, catalog)["name"], "work")
        for value, expected in (("@CoMpLeTe100", "Complete"), ("/fIXaLL", "fa")):
            self.assertEqual(ai.resolve(value, catalog)["name"], expected)
        self.assertEqual(ai.capture("@w Keep /Some/Path ABC")[1], " Keep /Some/Path ABC")

    def test_dependency_order_and_final_revision(self):
        host = Host((Gate("release", ("build",)), Gate("build")))
        report = run_w(host)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(host.trace[:4], [("COMPLETE100", "build", "r0"),
                          ("FixAll", "build", "r0"), ("COMPLETE100", "release", "r1"),
                          ("FixAll", "release", "r1")])
        self.assertEqual(host.trace[-2:], [("COMPLETE100", "build", "r2"),
                                          ("COMPLETE100", "release", "r2")])
        self.assertEqual(report["terminal"]["revision"], "r2")

    def test_prepassing_gates_still_receive_fixall(self):
        host = Host()
        host.fixed = {"build", "release"}
        self.assertEqual(run_w(host)["status"], "VERIFIED")
        self.assertEqual(sum(x[0] == "FixAll" for x in host.trace), 2)

    def test_discovery_only(self):
        host = Host()
        report = run_w(host, discovery_only=True)
        self.assertEqual(report["status"], "DISCOVERED")
        self.assertEqual(host.trace, [])

    def test_denied_gate_blocks_before_mutation(self):
        host = Host()
        host.denied.add("release")
        self.assertEqual(run_w(host)["status"], "BLOCKED")
        self.assertEqual(host.trace, [])

    def test_rediscovery_includes_new_gate(self):
        host = Host((Gate("build"),))
        def change(h, gate):
            h.gates = (Gate("build"), Gate("new", ("build",)))
            h.change = None
        host.change = change
        report = run_w(host)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(report["rounds"], 2)
        self.assertIn("new", host.fixed)

    def test_revalidate_earlier_gate_after_later_repair(self):
        host = Host()
        def change(h, gate):
            if gate.id == "release":
                h.fixed.remove("build")
                h.change = None
        host.change = change
        report = run_w(host)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(report["rounds"], 2)

    def test_bounded_failure_skips_dependent_mutation(self):
        host = Host((Gate("build"), Gate("release", ("build",)), Gate("independent")))
        host.fail.add("build")
        report = run_w(host, max_rounds=3)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["rounds"], 3)
        self.assertEqual(report["unresolved"], ["build", "release"])
        self.assertFalse(any(x[:2] == ("FixAll", "release") for x in host.trace))
        self.assertIn("independent", host.fixed)

    def test_explicit_repair_blocker_stops(self):
        host = Host()
        host.block.add("build")
        self.assertEqual(run_w(host)["rounds"], 1)
        self.assertEqual(len(host.trace), 2)

    def test_stale_assessment_rejected(self):
        host = Host()
        host.stale = True
        self.assertIn("stale", run_w(host)["reason"])
        self.assertEqual(len(host.trace), 1)

    def test_terminal_reviews_cannot_be_stale(self):
        host = Host()
        host.bad_reviews = True
        report = run_w(host, max_rounds=2)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("stale review revision", report["reason"])

    def test_invalid_inventory_fails_closed(self):
        for gates in ((), (Gate("x"), Gate("x")), (Gate("x", ("missing",)),),
                      (Gate("x", ("y",)), Gate("y", ("x",)))):
            with self.subTest(gates=gates):
                host = Host(gates)
                self.assertEqual(run_w(host)["status"], "BLOCKED")
                self.assertEqual(host.trace, [])

    def test_recursive_dispatch_fails_closed(self):
        host = Host()
        host.change = lambda h, g: run_w(h)
        report = run_w(host)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("recursive", report["reason"])

    def test_cancellation_and_limits(self):
        host = Host()
        host.stop = True
        self.assertEqual(run_w(host)["reason"], "cancelled")
        self.assertEqual(host.trace, [])
        self.assertEqual(run_w(Host(), max_gates=1)["status"], "BLOCKED")
        for invalid in (0, 21, True):
            with self.assertRaises(ValueError):
                run_w(Host(), max_rounds=invalid)

    def test_adapter_failure_does_not_leak_exception(self):
        host = Host()
        def fail():
            raise RuntimeError("private fixture")
        host.discover = fail
        report = run_w(host)
        self.assertEqual(report["reason"], "host adapter failed")


if __name__ == "__main__":
    unittest.main()
