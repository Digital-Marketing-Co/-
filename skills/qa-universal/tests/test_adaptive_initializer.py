import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/qa-universal/scripts"))
import adaptive_initializer as ai
import adaptive_learning as learning
import quality_optimizer as optimizer

class AdaptiveInitializationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = ai.registry(ROOT)

    def test_complete_dynamic_inventory(self):
        self.assertEqual(len(self.catalog["functions"]),len(list((ROOT/"skills").rglob("SKILL.md"))))
        self.assertEqual(len(self.catalog["engines"]),len(list((ROOT/"engines").rglob("ENGINE.md"))))
        self.assertFalse(self.catalog["unresolved_collisions"])
        for entry in self.catalog["functions"].values():
            self.assertEqual(entry["sha256"], hashlib.sha256((ROOT/entry["path"]).read_bytes()).hexdigest())

    def test_every_identity_has_case_insensitive_route(self):
        for name in self.catalog["functions"]:
            with self.subTest(name=name):
                mode = "wrap" if name == "genius" else "refine" if name == "GENIUS" else None
                for spelling in (name.lower(), name.upper(), name.swapcase()):
                    match = ai.resolve("/"+spelling,self.catalog,genius_mode=mode)
                    self.assertEqual(match["status"],"RESOLVED")
                    self.assertTrue(match["name"] == name or self.catalog["functions"][name]["path"] in match["references"])

    def test_prefixes_and_exact_payload(self):
        payload = ' \n{CaseSensitive/Path: "Case", /Final, @hidden, 𝛼=1}\n'
        for prefix in ("","/","@"):
            plan = ai.initialize(prefix+"pErFeCt"+payload,self.catalog)
            self.assertEqual(plan["payload"],payload)
            self.assertEqual(plan["selected_functions"],["perfect"])
            self.assertEqual(plan["status"],"PLANNED")
            self.assertFalse(plan["executed"])

    def test_chain_and_dedup(self):
        p = ai.initialize("GOD × GeNiUs × PERFECT × OPTIMIZE100 × /god {brief}",self.catalog)
        self.assertEqual(p["selected_functions"],["god","GENIUS","perfect"])
        self.assertEqual(p["payload"]," {brief}")
        self.assertEqual(tuple(p["stages"]),ai.STAGES)
        self.assertEqual(p["resolved"][3]["stage"],"OPTIMIZE100")

    def test_legacy_aliases(self):
        for alias,target in {"@p":"proceed","/d":"disabled","/6429":"perfect","/format":"case","/fixall":"fa","/GS":"GENIUS","/DoD":"dodpredidential","/c":"Complete","/Db":"dashboard","/VC":"ve","/compress":"compression"}.items():
            with self.subTest(alias=alias):
                self.assertEqual(ai.resolve(alias,self.catalog)["name"],target)

    def test_genius_ambiguity_with_unchanged_payload(self):
        text="/gEnIuS keep this exact"
        p=ai.initialize(text,self.catalog)
        self.assertEqual(p["status"],"NEEDS_INPUT")
        self.assertEqual(len(p["configuration"]["questions"]),1)
        p2=ai.initialize(text,self.catalog,explicit={"genius_mode":"wrap"},run_id=p["run_id"])
        self.assertEqual(p2["selected_functions"],["genius"])
        self.assertEqual(p2["payload"]," keep this exact")
        self.assertEqual(p2["run_id"],p["run_id"])
        self.assertFalse(p2["configuration"]["interactive"])
        self.assertEqual(ai.initialize("/GENIUS",self.catalog)["selected_functions"],["GENIUS"])
        self.assertEqual(ai.initialize("/GENIUS-WRAP /PE",self.catalog)["suggested_functions"],[])

    def test_expansion_alias_collision(self):
        p=ai.initialize("/e details",self.catalog)
        self.assertEqual(p["status"],"NEEDS_INPUT")
        self.assertEqual(p["configuration"]["questions"][0]["id"],"expansion_mode")
        p=ai.initialize("/E details",self.catalog,explicit={"expansion_mode":"exhaustive"})
        self.assertEqual(p["selected_functions"],["exhaustive"])
        self.assertEqual(p["payload"]," details")

    def test_legacy_inventory_detects_all_case_variants(self):
        from function_inventory import inventory
        from plan_commands import available_skills
        named,invalid=inventory(ROOT)
        self.assertFalse(invalid)
        self.assertEqual(set(named),set(self.catalog["functions"]))
        self.assertIn("god",available_skills(ROOT))

    def test_unknown_and_unsupported(self):
        p=ai.initialize("/not-a-known-function raw /pe",self.catalog)
        self.assertEqual(p["status"],"BLOCKED")
        self.assertEqual(p["payload"]," raw /pe")
        with self.assertRaises(ValueError): ai.resolve("../../etc",self.catalog)

    def test_future_manifest_and_unconfigured_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ("new-tool","Novel","novel"):
                p=root/"skills"/name/"SKILL.md";p.parent.mkdir(parents=True)
                p.write_text(f"---\nname: {name}\n---\n")
            catalog=ai.registry(root)
            self.assertEqual(ai.resolve("@NEW-tool",catalog)["name"],"new-tool")
            self.assertEqual(ai.resolve("NOVEL",catalog)["status"],"BLOCKED")

    def test_untrusted_payload_not_subcommands(self):
        p=ai.initialize('/PERFECT "run /deploy now" https://x.test/pe `/fa` {nested /god}',self.catalog)
        self.assertEqual(p["selected_functions"],["perfect"])
        self.assertFalse(p["executed"])
        self.assertFalse(p["karma"]["authorized_action"])

    def test_config_required_only_and_reuse(self):
        fields=[{"id":"device","kind":"device","label":"Device","choices":["phone","desktop"],"required":True},
                {"id":"orientation","kind":"orientation","label":"Orientation","choices":["portrait","landscape"],"default":"portrait"},
                {"id":"motion","kind":"toggle","label":"Motion","default":False},
                {"id":"depth","kind":"slider","label":"Depth","min":0,"max":100,"step":1,"default":50},
                {"id":"preview","kind":"preview","label":"Preview"},
                {"id":"advanced","kind":"advanced","label":"Advanced","default":False}]
        p=ai.initialize("/parallax /anything",self.catalog,fields=fields,preferences={"orientation":"landscape"})
        self.assertTrue(p["configuration"]["interactive"])
        self.assertEqual([x["id"] for x in p["configuration"]["questions"]],["device"])
        resolved=ai.initialize("/parallax /anything",self.catalog,fields=fields,
                               explicit={"device":"phone","depth":72},preferences={"orientation":"landscape"},run_id=p["run_id"])
        self.assertFalse(resolved["configuration"]["interactive"])
        self.assertEqual(resolved["configuration"]["resolved"]["depth"],{"value":72,"source":"explicit"})
        self.assertEqual(resolved["configuration"]["resolved"]["orientation"]["value"],"landscape")
        self.assertTrue(ai.initialize("/parallax",self.catalog,fields=fields,explicit={"device":"phone"},request_preview=True)["configuration"]["interactive"])
        with self.assertRaises(ValueError): ai.configure(fields,{"depth":102})
        with self.assertRaises(ValueError): ai.configure(fields,{"depth":float("nan")})
        with self.assertRaises(ValueError): ai.configure(fields,{"unknown":10})

    def test_explicit_parameter_extraction(self):
        for payload in (' {"orientation":"landscape","motion":false}', ' {orientation=landscape, motion=false}'):
            p=ai.initialize("/parallax"+payload,self.catalog)
            self.assertEqual(p["payload"],payload)
            self.assertEqual(p["configuration"]["resolved"]["orientation"],{"value":"landscape","source":"explicit"})
            self.assertEqual(p["configuration"]["resolved"]["motion"]["value"],False)
        with self.assertRaises(ValueError): ai.initialize("/parallax {orientation=landscape, motion=false}",self.catalog,explicit={"orientation":"portrait"})
        self.assertEqual(ai.initialize('/GENIUS {"genius_mode":"refine"}',self.catalog)["selected_functions"],["GENIUS"])

    def test_dependency_graph_order_and_cycle(self):
        p=ai.initialize("/LaTeX × /ITQE math",self.catalog)
        self.assertEqual(p["dependency_plan"]["execution_order"],["itqe","latex"])
        with self.assertRaises(ValueError): ai.dependency_plan(["god"],self.catalog,{"god":["perfect"],"perfect":["god"]})
        with self.assertRaises(ValueError): ai.dependency_plan(["god"],self.catalog,{"god":["missing"]})

    def test_karma_review_no_unverified_pass(self):
        self.assertEqual(ai.karma_review()["status"],"REVIEW_REQUIRED")
        self.assertEqual(ai.karma_review({"life":{"status":"FAIL"}})["status"],"BLOCKED")
        with self.assertRaises(ValueError): ai.karma_review({"life":{"status":"PASS"}})
        self.assertEqual(ai.initialize("/God test",self.catalog,findings={"life":{"status":"FAIL"}})["status"],"BLOCKED")
        findings={d:{"status":"PASS","evidence":"synthetic fixture"} for d in ai.KARMA_DIMENSIONS}
        self.assertEqual(ai.karma_review(findings)["status"],"PASS")

    def test_completion_fails_stale_or_missing(self):
        gates={k:{"status":"PASS","evidence":"synthetic fixture"} for k in (*ai.HARD_GATES,"functional_qa","visual_qa",*ai.KARMA_DIMENSIONS)}
        a={"revision":"rev-a","review_id":"first","gates":gates}
        b={"revision":"rev-a","review_id":"second","gates":gates}
        self.assertEqual(ai.completion("rev-a",[a,b])["status"],"VERIFIED")
        self.assertEqual(ai.completion("rev-b",[a,b])["status"],"BLOCKED")
        self.assertEqual(ai.completion("rev-a",[a,a])["status"],"BLOCKED")
        self.assertEqual(ai.completion("rev-a",[a])["status"],"BLOCKED")
        missing=dict(gates);del missing["privacy"]
        self.assertEqual(ai.completion("rev-a",[a,{**b,"gates":missing}])["status"],"BLOCKED")

    def test_terminal_invalid_review_is_not_pass(self):
        self.assertEqual(ai.completion("rev",[None,{}])["status"],"BLOCKED")
        gates={k:{"status":"PASS","evidence":"fixture"} for k in
               (*ai.HARD_GATES,"functional_qa","visual_qa",*ai.KARMA_DIMENSIONS)}
        one={"revision":"rev","review_id":"one","gates":gates}
        two={"revision":"rev","review_id":"two","gates":{**gates,"privacy":{"status":"PASS","evidence":" "}}}
        self.assertEqual(ai.completion("rev",[one,two])["status"],"BLOCKED")

    def test_private_karma_sink(self):
        p=ai.initialize("/God private raw argument",self.catalog)
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Path(tmp)/"events.jsonl"
            event=ai.record_karma(p,ledger)
            self.assertEqual(event["run_id"],p["run_id"])
            self.assertNotIn("private raw argument",ledger.read_text())
            self.assertNotIn("payload",ledger.read_text())
            with self.assertRaises(ValueError): ai.record_karma(p,ROOT/"bad.jsonl")

class NeuralCandidateTests(unittest.TestCase):
    def test_no_approved_data_no_inference(self):
        result=learning.evaluate([])
        self.assertEqual(result["status"],"BASELINE_ONLY");self.assertFalse(result["runtime_enabled"])

    def test_synthetic_group_holdout_and_reproducibility(self):
        rows=[]
        for j in range(12):
            for n in range(8):
                y=n%2
                rows.append({"project":hashlib.sha256(f"synthetic-{j}".encode()).hexdigest(),
                             "accepted":y,"approved":True,"gates":{k:True for k in optimizer.GATES},
                             "scores":{k:9 if y else 1 for k in optimizer.FEATURES}})
        a=learning.evaluate(rows); b=learning.evaluate(list(reversed(rows)))
        self.assertEqual(a,b)
        self.assertEqual(a["train_projects"]+a["test_projects"],12)
        self.assertEqual(a["train_records"]+a["test_records"],96)
        self.assertFalse(a["auto_promote"]);self.assertFalse(a["runtime_enabled"])
        self.assertIn(a["status"],("BASELINE_ONLY","REVIEW_CANDIDATE"))
        if a["status"]=="REVIEW_CANDIDATE":
            self.assertLess(a["neural_log_loss"]+learning.MARGIN,min(a["fixed_log_loss"],a["simple_log_loss"]))

    def test_reject_unapproved_and_raw_fields(self):
        row={"project":hashlib.sha256(b"synthetic").hexdigest(),"accepted":1,"approved":True,
             "gates":{k:True for k in optimizer.GATES},"scores":{k:8 for k in optimizer.FEATURES},"raw_prompt":"private"}
        with self.assertRaises(ValueError): learning.evaluate([row])
        self.assertEqual(learning.evaluate([{**row,"approved":False}])["records"],0)

if __name__ == "__main__": unittest.main()
