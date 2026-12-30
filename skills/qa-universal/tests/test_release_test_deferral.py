"""Synthetic release evidence and exact-context deferral tests."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_test_deferral as policy

NOW = 1798668000
GATES = ("build", "security", "accessibility", "preview")


def identity():
    return {"repository": "owner/repo", "target_ref": "main", "head_sha": "a"*40,
            "base_sha": "b"*40, "candidate_sha": "c"*40, "execution_context": "test-merge",
            "deployment_context": "preview-id", "policy_sha256": "d"*64,
            "dependency_sha256": "e"*64, "configuration_sha256": "f"*64}


def evidence(context, gates=GATES, now=NOW):
    return {"context": copy.deepcopy(context), "production_ready": True, "readback_verified": True,
            "inventory_complete": True, "authorized": True, "karma_pass": True,
            "unresolved_error_count": 0, "provider_evidence": "provider/readback/1",
            "observed_at": now, "gates": [
                {"gate_id": g, "context": copy.deepcopy(context), "status": "completed",
                 "conclusion": "success", "executed": True, "readback_verified": True,
                 "rerun_required": False, "run_id": "run-"+g, "evidence": "provider/check/"+g,
                 "passed_at": now-100, "valid_until": now+3600}
                for g in gates]}


class DeferralTests(unittest.TestCase):
    def setUp(self):
        self.context = identity()
        self.proof = evidence(self.context)

    def decide(self, gates=GATES, now=NOW):
        return policy.evaluate(self.context, self.proof, gates, now=now)

    def blocked(self, reason=None):
        result = self.decide()
        self.assertEqual(result["decision"], "RUN_REQUIRED")
        self.assertEqual(result["reused"], [])
        self.assertIsNone(result["defer_until"])
        if reason is not None:
            self.assertEqual(result["reason"], reason)

    def test_clean_exact_candidate_defers_only_existing_passes(self):
        r = self.decide()
        self.assertEqual(r["decision"], "DEFER_REDUNDANT_RETESTS")
        self.assertEqual(r["defer_until"], NOW + 3600)
        self.assertEqual([x["gate_id"] for x in r["reused"]], list(GATES))
        self.assertTrue(all(x["run_id"].startswith("run-") for x in r["reused"]))

    def test_every_context_change_invalidates(self):
        for key in policy.CONTEXT_KEYS:
            with self.subTest(key=key):
                self.context = identity()
                self.proof = evidence(self.context)
                self.context[key] = "0"*len(self.context[key]) if "sha" in key else "different"
                self.blocked("CONTEXT_CHANGED_OR_MISSING")

    def test_record_context_must_match(self):
        self.proof["gates"][0]["context"]["deployment_context"] = "other"
        self.blocked("GATE_CONTEXT_CHANGED")

    def test_each_readiness_boolean_must_be_proven(self):
        for key in ("production_ready", "readback_verified", "inventory_complete", "authorized", "karma_pass"):
            with self.subTest(key=key):
                self.proof = evidence(self.context)
                self.proof[key] = "true"
                self.blocked("READINESS_NOT_VERIFIED")

    def test_error_count_cannot_be_unknown_boolean_or_nonzero(self):
        for value in (None, False, 1, -1):
            self.proof["unresolved_error_count"] = value
            self.blocked("UNRESOLVED_OR_UNKNOWN_ERRORS")

    def test_latest_checks_must_be_real_passes(self):
        for k,v in (("status","queued"), ("status","in_progress"), ("conclusion","failure"),
                    ("conclusion","skipped"), ("conclusion","cancelled"), ("conclusion","neutral"),
                    ("executed",False), ("readback_verified",False), ("rerun_required",True)):
            with self.subTest(k=k,v=v):
                self.proof = evidence(self.context)
                self.proof["gates"][0][k] = v
                self.blocked("GATE_NOT_ELIGIBLE")

    def test_missing_duplicate_extra_gate(self):
        self.proof["gates"].pop()
        self.blocked("INCOMPLETE_GATE_EVIDENCE")
        self.proof = evidence(self.context)
        self.proof["gates"][-1] = self.proof["gates"][0]
        self.blocked("MISMATCHED_GATE_INVENTORY")
        self.proof = evidence(self.context)
        self.proof["gates"][-1]["gate_id"] = "unexpected"
        self.blocked("MISMATCHED_GATE_INVENTORY")

    def test_inventory_change_rejects_reuse(self):
        for gates in ((), ("build", "build"), (*GATES, "new"), GATES[:-1]):
            self.assertEqual(self.decide(gates)["decision"],"RUN_REQUIRED")

    def test_provider_and_run_references_are_required(self):
        self.proof["provider_evidence"] = ""
        self.blocked("MISSING_PROVIDER_EVIDENCE")
        for key in ("run_id", "evidence"):
            self.proof = evidence(self.context)
            self.proof["gates"][0][key] = ""
            self.blocked("MISSING_RUN_EVIDENCE")

    def test_readbacks_cannot_be_old_or_future(self):
        for observed in (NOW-301, NOW-300, NOW+1, None):
            self.proof["observed_at"] = observed
            self.blocked("STALE_PROVIDER_READBACK")

    def test_expired_future_pass_and_policy_cap(self):
        for field,value in (("valid_until", NOW), ("passed_at", NOW+1), ("passed_at", NOW-86400)):
            self.proof = evidence(self.context)
            self.proof["gates"][0][field]=value
            self.blocked("EXPIRED_OR_INVALID_PASS")
        self.proof = evidence(self.context)
        for row in self.proof["gates"]:
            row["valid_until"] = NOW + 200000
        self.assertEqual(self.decide()["defer_until"], NOW-100+86400)

    def test_shortest_provider_expiration_wins(self):
        self.proof["gates"][1]["valid_until"] = NOW+30
        self.assertEqual(self.decide()["defer_until"], NOW+30)

    def test_two_reviews_must_match_full_context_and_freshness(self):
        p = self.decide()
        reviews = [{"release_context":copy.deepcopy(self.context),"reviewed_at":NOW,"release_evidence_sha256":p["release_evidence_sha256"]},
                   {"release_context":copy.deepcopy(self.context),"reviewed_at":NOW,"release_evidence_sha256":p["release_evidence_sha256"]}]
        self.assertTrue(policy.reviews_current(self.context,reviews,p,now=NOW))
        reviews[1]["release_context"]["configuration_sha256"] = "0"*64
        self.assertFalse(policy.reviews_current(self.context,reviews,p,now=NOW))
        reviews[1]["release_context"] = self.context
        reviews[1]["reviewed_at"] = NOW-101
        self.assertFalse(policy.reviews_current(self.context,reviews,p,now=NOW))

    def test_malformed_or_expired_reuse_plan_cannot_validate_reviews(self):
        plan = self.decide()
        reviews = [{"release_context": self.context, "reviewed_at": NOW, "release_evidence_sha256":plan["release_evidence_sha256"]}] * 2
        for p in ({**plan, "reused": [{}]}, {**plan, "defer_until": NOW},
                  {**plan, "defer_until": None}, {**plan, "reused": "invalid"}):
            self.assertFalse(policy.reviews_current(self.context, reviews, p, now=NOW))

    def test_live_readback_deadline_and_exact_run_review(self):
        first=self.decide()
        self.assertEqual(first["recheck_at"],NOW+300)
        reviews=[{"release_context":self.context,"reviewed_at":NOW,"release_evidence_sha256":first["release_evidence_sha256"]}]*2
        self.assertTrue(policy.reviews_current(self.context,reviews,first,now=NOW+299))
        self.assertFalse(policy.reviews_current(self.context,reviews,first,now=NOW+300))
        wrong=[{**r,"release_evidence_sha256":"0"*64} for r in reviews]
        self.assertFalse(policy.reviews_current(self.context,wrong,first,now=NOW))
        old=[{**r,"reviewed_at":NOW-1} for r in reviews]
        self.assertFalse(policy.reviews_current(self.context,old,first,now=NOW))
        self.proof["observed_at"]=NOW+5
        final=self.decide(now=NOW+5)
        self.assertTrue(policy.reviews_current(self.context,reviews,final,initial_plan=first,now=NOW+5))
        self.proof["gates"][0]["run_id"]="new-run"
        changed=self.decide(now=NOW+5)
        self.assertFalse(policy.reviews_current(self.context,reviews,changed,initial_plan=first,now=NOW+5))

    def test_final_readback_cannot_extend_initial_test_expiry(self):
        self.proof["gates"][0]["valid_until"]=NOW+10
        first=self.decide()
        reviews=[{"release_context":self.context,"reviewed_at":NOW,
                  "release_evidence_sha256":first["release_evidence_sha256"]}]*2
        self.proof["gates"][0]["valid_until"]=NOW+1000
        self.proof["observed_at"]=NOW+11
        final=self.decide(now=NOW+11)
        self.assertFalse(policy.reviews_current(self.context,reviews,final,
                                                initial_plan=first,now=NOW+11))

    def test_invalid_or_empty_current_context(self):
        for bad in ({}, None, {**self.context,"head_sha":"not-a-sha"}):
            self.assertEqual(policy.evaluate(bad,self.proof,GATES,now=NOW)["decision"],"RUN_REQUIRED")


if __name__ == "__main__":
    unittest.main()
