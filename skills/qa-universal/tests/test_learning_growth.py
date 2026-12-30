import copy
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/qa-universal/scripts"))
import adaptive_initializer as ai
import learning_growth as growth
import quality_optimizer as baseline


def opaque(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def records(groups=12, per_group=6, origin="synthetic-fixture"):
    return [{"sample_id": opaque(f"{p}:{n}"), "project": opaque(p),
             "task_class": "general", "origin": origin, "approved": True,
             "accepted": n % 2, "scores": {k: 9 if n % 2 else 1 for k in baseline.FEATURES},
             "gates": {k: True for k in baseline.GATES}}
            for p in range(groups) for n in range(per_group)]


def evidence(**kwargs):
    return {"id": "web-search", "state": "AVAILABLE", "evidence_sha256": opaque("fixture"),
            "authorized": True, "zero_cost": True, **kwargs}


class LearningGrowthTests(unittest.TestCase):
    def test_catalog_and_unknown(self):
        data, entries = growth.capability_catalog()
        self.assertGreater(len(entries), 100)
        self.assertEqual(len(data["groups"]), 10)
        self.assertEqual(growth.capability_snapshot()["available"], 0)
        self.assertEqual({e["kind"] for e in entries.values()},
                         {"method-reference", "documented-product", "local-reference"})

    def test_host_evidence(self):
        state = growth.capability_snapshot([evidence(), evidence(id="novel-host-tool"),
             evidence(id="blocked-tool", authorized=False), evidence(id="paid-tool", zero_cost=False)])
        self.assertEqual(state["available"], 2)
        self.assertEqual(state["observed_states"]["blocked-tool"], "BLOCKED")
        self.assertEqual(state["observed_states"]["paid-tool"], "BLOCKED")
        self.assertFalse(state["automatic_activation"])

    def test_bad_evidence(self):
        for declarations in ([evidence(), evidence()], [evidence(evidence_sha256="fake")],
                             [evidence(authorized=1)], [evidence(id="MixedCase")]):
            with self.assertRaises(ValueError):
                growth.capability_snapshot(declarations)

    def test_no_data_and_karma(self):
        self.assertEqual(growth.plan()["data_review"], "NO_DATA_SUPPLIED")
        self.assertEqual(growth.plan(object())["data_review"], "KARMA_REQUIRED")
        self.assertEqual(growth.plan(object())["growth"]["submitted"], 0)
        with self.assertRaises(ValueError):
            growth.plan(object(), karma_pass=True)

    def test_approved_schema(self):
        row = records()[0]
        for bad in ({**row, "raw_prompt": "private"}, {**row, "project": "private"},
                    {**row, "accepted": True}, {**row, "scores": {**row["scores"], "correctness": 11}}):
            with self.assertRaises(ValueError):
                growth.review_records([bad], synthetic=True)
        _, result = growth.review_records([{"approved": False, "private": "not collected"}])
        self.assertEqual(result["excluded"]["unapproved"], 1)

    def test_dedup_conflict_and_cohort(self):
        rows = records()
        other = copy.deepcopy(rows[0]); other["project"] = opaque("other")
        other["task_class"] = "software"
        _, result = growth.review_records(rows + [rows[1], other], synthetic=True)
        self.assertEqual(result["eligible_unique"], len(rows)-1)
        self.assertEqual(result["excluded"]["duplicate_observations"], 1)
        self.assertEqual(result["excluded"]["conflicting_observations"], 1)
        self.assertEqual(growth.review_records(rows + [other], task_class="software", synthetic=True)[1]["eligible_unique"], 0)

    def test_filter_and_isolation(self):
        row = records()[0]
        real = {**row, "sample_id":opaque("real"), "origin":"approved-feedback"}
        failed = {**real, "sample_id":opaque("failed"), "gates":{**real["gates"],"privacy":False}}
        other = {**real, "sample_id":opaque("other-task"), "task_class":"software"}
        clean, result = growth.review_records([row, real, failed, other])
        self.assertEqual(len(clean), 1)
        self.assertEqual(result["excluded"], {"excluded_origin":1, "failed_gate":1,"other_task":1})
        self.assertEqual(growth.review_records([row,real], synthetic=True)[1]["eligible_unique"], 1)

    def test_stable_split_and_coverage(self):
        rows = records()
        _, result = growth.review_records(rows, synthetic=True)
        self.assertEqual(result, growth.review_records(rows[::-1], synthetic=True)[1])
        self.assertEqual(result["train_projects"] + result["holdout_projects"], 12)
        self.assertEqual(result["holdout_records"], result["holdout_projects"] * 6)
        self.assertEqual(result["priority_gaps"], [])
        self.assertTrue(all(m["eligible_for_review"] for m in result["models"].values()))
        self.assertTrue(result["coverage_hints"])
        self.assertFalse(result["training_started"])
        self.assertNotIn("sample_id", str(result))

    def test_small_cohort_and_bound(self):
        _, result = growth.review_records(records(2), synthetic=True)
        self.assertTrue(result["priority_gaps"])
        self.assertFalse(any(m["eligible_for_review"] for m in result["models"].values()))
        with self.assertRaises(ValueError):
            growth.review_records([None] * (growth.MAX_RECORDS + 1))

    def test_explicit_candidate_evaluation(self):
        rows = records()
        for model in growth.MODELS:
            with self.subTest(model=model):
                blocked = growth.evaluate_candidate(object(), model=model, karma_pass=True)
                self.assertEqual(blocked["status"], "BLOCKED")
                small = growth.evaluate_candidate(rows[:6], model=model, synthetic=True,
                              training_authorized=True, karma_pass=True)
                self.assertFalse(small["training_started"])
                report = growth.evaluate_candidate(rows, model=model, synthetic=True,
                              training_authorized=True, karma_pass=True)
                self.assertTrue(report["training_started"])
                self.assertIn(report["status"], ("REVIEW_CANDIDATE","BASELINE_ONLY"))
                self.assertFalse(report["auto_promote"])
                self.assertFalse(report["runtime_enabled"])
                self.assertNotIn("weights", report["metrics"])

    def test_shared_initializer_inheritance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("admiral", "god", "genius", "genius-refine", "perfect", "pe", "Complete", "work", "fa"):
                p = root / "skills" / name / "SKILL.md"
                p.parent.mkdir(parents=True)
                p.write_text("---\nname: "+name+"\n---\n")
            catalog = ai.registry(root)
            findings = {key:{"status":"PASS","evidence":"synthetic fixture"}
                        for key in ai.KARMA_DIMENSIONS}
            rows = records(origin="approved-feedback")
            for name in ("admiral","god","gs","perfect","pe","complete100","w","fixall"):
                result = ai.initialize(name+" {original payload}", catalog, findings=findings,
                          learning_records=rows, capability_evidence=[evidence()])
                self.assertEqual(result["learning"]["growth"]["eligible_unique"], len(rows))
                self.assertEqual(result["learning"]["capabilities"]["available"], 1)
                self.assertFalse(result["executed"])
            wrapper = ai.initialize("genius-wrap {verbatim}", catalog, findings=findings,
                                    learning_records=object())
            self.assertEqual(wrapper["learning"]["data_review"], "KARMA_REQUIRED")
            self.assertEqual(wrapper["payload"], " {verbatim}")
            blocked = ai.initialize("admiral sample", catalog, learning_records=object())
            self.assertEqual(blocked["learning"]["data_review"], "KARMA_REQUIRED")


if __name__ == "__main__":
    unittest.main()
