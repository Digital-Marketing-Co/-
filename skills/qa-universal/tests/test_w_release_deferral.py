"""W integration: reuse previously executed checks; never waive the terminal gates."""
import copy
import time
import unittest

from test_release_test_deferral import identity, evidence, policy
from test_w_completion import Host
from completion_gates import run_w


class ReadyHost(Host):
    def __init__(self):
        super().__init__()
        self.context = identity()
        self.revision = self.context["candidate_sha"]
        self.fixed = {g.id for g in self.gates}
        self.now = int(time.time())
        self.proof = evidence(self.context, tuple(g.id for g in self.gates), self.now)
        self.readbacks = 0
        self.changed = False

    def production_context(self, snapshot):
        return copy.deepcopy(self.context)

    def production_readiness(self, context):
        self.readbacks += 1
        return copy.deepcopy(self.proof)

    def reviews(self, revision):
        result = super().reviews(revision)
        for row in result:
            row["release_context"] = copy.deepcopy(self.context)
            row["reviewed_at"] = self.now
            row["release_evidence_sha256"] = policy.evaluate(self.context, self.proof, tuple(g.id for g in self.gates), now=self.now).get("release_evidence_sha256")
        return result


class WReleaseDeferralTests(unittest.TestCase):
    def test_verified_clean_build_avoids_test_and_repair_callbacks(self):
        host = ReadyHost()
        report = run_w(host)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(host.trace, [])
        self.assertEqual(host.readbacks, 2)
        self.assertEqual(report["test_deferral"]["decision"], "DEFER_REDUNDANT_RETESTS")
        self.assertEqual(len(report["events"]), 6)
        self.assertEqual({r["execution"] for r in report["events"]},
                         {"REUSED_EXECUTED_PASS", "VERIFIED_NOOP"})

    def test_failure_pending_missing_or_expired_pass_runs_normal_work(self):
        for patch in ({"conclusion":"failure"}, {"status":"in_progress"},
                      {"rerun_required":True}, {"valid_until":0}):
            with self.subTest(patch=patch):
                host = ReadyHost()
                host.proof["gates"][0].update(patch)
                r = run_w(host)
                self.assertEqual(r["status"], "VERIFIED")
                self.assertNotIn("test_deferral",r)
                self.assertEqual(len(host.trace),6)

    def test_denied_gate_prevents_any_readiness_or_execution(self):
        host = ReadyHost()
        host.denied.add("release")
        self.assertEqual(run_w(host)["status"],"BLOCKED")
        self.assertEqual(host.readbacks,0)
        self.assertEqual(host.trace,[])

    def test_stale_terminal_review_never_certifies_reuse(self):
        host = ReadyHost()
        host.bad_reviews = True
        r = run_w(host,max_rounds=1)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertNotIn("test_deferral",r)

    def test_changed_context_between_readbacks_runs_ordinary_path(self):
        host = ReadyHost()
        original = host.reviews
        def changed(revision):
            r = original(revision)
            host.context["configuration_sha256"] = "0"*64
            return r
        host.reviews = changed
        r = run_w(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertNotIn("test_deferral",r)
        self.assertTrue(host.trace)

    def test_review_without_run_fingerprint_falls_back(self):
        host = ReadyHost()
        original = host.reviews
        def legacy(revision):
            reviews = original(revision)
            for review in reviews:
                review.pop("release_evidence_sha256")
            return reviews
        host.reviews = legacy
        report = run_w(host)
        self.assertEqual(report["status"],"VERIFIED")
        self.assertNotIn("test_deferral",report)
        self.assertTrue(host.trace)

    def test_context_drift_during_provider_readback_falls_back(self):
        host=ReadyHost()
        original=host.production_readiness
        def drift(context):
            proof=original(context)
            host.context["deployment_context"]="new-runtime"
            return proof
        host.production_readiness=drift
        report=run_w(host)
        self.assertEqual(report["status"],"VERIFIED")
        self.assertNotIn("test_deferral",report)
        self.assertTrue(host.trace)

    def test_discovery_only_never_invokes_provider(self):
        host = ReadyHost()
        self.assertEqual(run_w(host,discovery_only=True)["status"],"DISCOVERED")
        self.assertEqual(host.readbacks,0)

    def test_adapter_readback_exception_is_not_a_pass(self):
        host = ReadyHost()
        def broken(context):
            raise RuntimeError("private token")
        host.production_readiness = broken
        r = run_w(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertNotIn("test_deferral",r)
        self.assertTrue(host.trace)

    def test_changed_snapshot_after_readback_restarts_before_testing(self):
        host = ReadyHost()
        original = host.production_readiness
        from completion_gates import Gate
        def altered(context):
            result = original(context)
            host.gates += (Gate("new"),)
            host.fixed.add("new")
            host.production_readiness = original
            return result
        host.production_readiness = altered
        r = run_w(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertNotIn("test_deferral",r)
        self.assertTrue(any(x[1]=="new" for x in host.trace))

if __name__ == "__main__":
    unittest.main()
