import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("orchestration", ROOT / "scripts/function_orchestration.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("GENIUS", "genius", "God", "god", "Final", "final", "perfect", "4629",
                     "fa", "proceed", "disabled", "itqe", "latex", "banner", "images",
                     "Complete", "expound", "exhaustive", "qa-universal"):
            p = self.root / "skills" / name / "SKILL.md"
            p.parent.mkdir(parents=True)
            p.write_text(f"---\nname: '{name}'\nmetadata:\n  aliases: { '[FixAll]' if name == 'fa' else '[]'}\n---\n")
        self.reg = m.inventory(self.root)

    def test_real_registry_every_identifier_case_invariant(self):
        registry = m.inventory(ROOT)
        self.assertGreater(len(registry["entries"]), 3)
        for alias in registry["index"]:
            with self.subTest(alias=alias):
                self.assertEqual(m.resolve(registry, alias), m.resolve(registry, alias.upper()))
        represented = {entry["path"] for entry in registry["entries"]} | {entry["path"] for entry in registry["invalid"]}
        for path in (ROOT / "skills").glob("*/SKILL.md"):
            self.assertIn(str(path.relative_to(ROOT)), represented)

    def test_case_identity_and_payload(self):
        for command in ("/FiXaLl", "@FIXALL", "/fixall", "/ＦｉｘＡｌｌ"):
            r = m.resolve_invocation(self.reg, command + ' File/Aa.TXT "MiXeD"')
            self.assertEqual(r["name"], "fa")
            self.assertEqual(r["payload"], ' File/Aa.TXT "MiXeD"')

    def test_collision_is_not_case_based(self):
        for command in ("genius", "GENIUS", "GeNiUs", "/GOD", "Final", "e"):
            self.assertEqual(m.resolve(self.reg, command)["status"], "AMBIGUOUS")
        self.assertEqual(m.resolve(self.reg, "/GENIUS-WRAPPER")["name"], "genius")
        self.assertEqual(m.resolve(self.reg, "/gS")["name"], "GENIUS")
        self.assertEqual(m.resolve(self.reg, "/god-master")["name"], "God")

    def test_legacy_aliases(self):
        for command, result in [("/p", "proceed"), ("/d", "disabled"), ("/4629", "perfect"),
                                ("/PeRf", "perfect"), ("/C", "Complete")]:
            # Historical alias is PRF, not PERF.
            if command == "/PeRf":
                command = "/PrF"
            self.assertEqual(m.resolve(self.reg, command)["name"], result)

    def test_inert_and_dedup(self):
        p = m.plan(self.reg, 'https://example.org/FA "/GENIUS" `/god`\n> /final\n/FA @fixall /ITQE /LATEX /COMPLETE100')
        self.assertEqual(p["requested"], ["fa", "itqe", "latex", "complete100"])
        self.assertEqual(p["execution_order"], ["itqe", "latex", "fa", "complete100"])
        self.assertFalse(p["blocked"])

    def test_exact_duplicate_is_ambiguous(self):
        duplicate = self.root / "other" / "SKILL.md"
        duplicate.parent.mkdir()
        duplicate.write_text("---\nname: fa\n---\n")
        reg = m.inventory(self.root)
        self.assertEqual(m.resolve(reg, "FA")["status"], "AMBIGUOUS")

    def test_legacy_paths_are_not_commands(self):
        self.assertEqual(m.plan(self.reg, "File /skills/fa/SKILL.md and /FA.txt")["requested"], [])

    def test_dependency_and_terminal_order(self):
        p = m.plan(self.reg, "/complete100 /qa /fa /latex /images /perfect")
        order = p["execution_order"]
        for before, after in [("itqe", "latex"), ("perfect", "banner"), ("banner", "images"),
                              ("fa", "qa-universal"), ("qa-universal", "complete100")]:
            self.assertLess(order.index(before), order.index(after))

    def test_unknown_and_collision_block(self):
        self.assertTrue(m.plan(self.reg, "/GENIUS")["blocked"])
        self.assertTrue(m.plan(self.reg, "/NoSuchCommand")["blocked"])

    def test_dag_cycle_and_missing(self):
        for edges in ({"a": ["b"], "b": ["a"]}, {"a": ["missing"]}):
            with self.assertRaises(ValueError):
                m.batches(edges)
        self.assertEqual(m.batches({"b": [], "a": [], "c": ["a", "b"]}), [["a", "b"], ["c"]])

    def test_alias_chain_cycle_and_collision(self):
        path = self.root / "skills/alias/aliases.json"
        path.parent.mkdir()
        path.write_text('{"schema_version":1,"aliases":{"a":"b","b":"a","FA":"perfect","test":"fixall"}}')
        reg = m.inventory(self.root)
        self.assertTrue(reg["invalid"])
        self.assertEqual(m.resolve(reg, "fa")["status"], "AMBIGUOUS")
        self.assertEqual(m.resolve(reg, "test")["name"], "fa")

    def test_complete100_fails_closed(self):
        r = {"a": {"status": "PASS", "revision": "v1", "evidence": "actual"},
             "qa": {"status": "PASS", "revision": "old", "evidence": "actual"}}
        self.assertEqual(m.complete100("v1", ["a"], ["qa"], r)["status"], "INCOMPLETE")
        r["qa"].update(revision="v1", status="NOT APPLICABLE", reason="verified no math")
        self.assertEqual(m.complete100("v1", ["a"], ["qa"], r)["status"], "INCOMPLETE")
        sweeps = [{"revision": "v1", "clean_pass": i, "gates": {"qa": r["qa"]}} for i in (1, 2)]
        self.assertEqual(m.complete100("v1", ["a"], ["qa"], r, sweeps)["percentage"], 100)
        self.assertEqual(m.complete100("v1", [], [], {})["status"], "BLOCKED")

    def test_repair_then_two_clean_sweeps(self):
        calls = []
        def execute(name, revision):
            calls.append((name, revision))
            return {"revision": revision, "status": "PASS", "evidence": "test"}
        def verify(name, revision, count):
            return {"revision": revision, "status": "FAIL" if revision == "v1" else "PASS",
                    "evidence": f"gate {count}"}
        def revalidate(name, revision, old):
            calls.append(("revalidated " + name, revision))
            return {**old, "revision": revision}
        result = m.optimize100({"a": [], "b": ["a"], "c": []}, ["qa", "vqa"], "v1",
                               execute, verify, lambda *_: ("v2", ["a"]), revalidate=revalidate)
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(result["repairs"], 1)
        self.assertEqual([p["clean_pass"] for p in result["history"] if "clean_pass" in p], [1, 2])
        self.assertIn(("b", "v2"), calls)
        self.assertIn(("revalidated c", "v2"), calls)
        self.assertNotIn(("c", "v2"), calls)

    def test_budget_and_blocker(self):
        def execute(name, revision):
            return {"revision": revision, "status": "PASS", "evidence": "test"}
        def fail(name, revision, count):
            return {"revision": revision, "status": "FAIL", "evidence": "failed"}
        retries = []
        def repair(name, revision):
            retries.append(revision)
            return (revision + "x", ["a"])
        r = m.optimize100({"a": []}, ["qa"], "v1", execute, fail, repair, max_repairs=2)
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertEqual(len(retries), 2)
        def blocker(*args):
            raise RuntimeError("unavailable")
        r = m.optimize100({"a": []}, ["qa"], "v1", blocker, fail, repair)
        self.assertEqual(r["status"], "BLOCKED")
        self.assertEqual(r["repairs"], 0)


if __name__ == "__main__":
    unittest.main()
