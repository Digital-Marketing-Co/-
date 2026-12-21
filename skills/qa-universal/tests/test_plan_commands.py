import importlib.util
import unittest
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
spec = importlib.util.spec_from_file_location("planner", Path(__file__).resolve().parents[1] / "scripts" / "plan_commands.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class CommandPlannerTests(unittest.TestCase):
    def test_order_independence(self):
        a = module.plan("Please /images create a report /banner")
        b = module.plan("Please /banner create a report /images")
        self.assertEqual(a["execution_order"], b["execution_order"])
        self.assertEqual(a["execution_order"], ["banner", "images"])

    def test_dedup(self):
        p = module.plan("/banner /banner /images /images")
        self.assertEqual(p["execution_order"], ["banner", "images"])

    def test_any_position(self):
        p = module.plan("Start with a report and later /images then /copyright.")
        self.assertEqual(p["execution_order"], ["banner", "images", "copyright"])

    def test_inert_source_and_url(self):
        p = module.plan("https://example.com/banner `/images` ```\n/banner\n```\n> /images\n/copyright")
        self.assertEqual(p["execution_order"], ["copyright"])

    def test_math_dependency(self):
        p = module.plan("/itqe /latex")
        self.assertEqual(p["execution_order"], ["latex", "itqe"])

    def test_personal_layout_frontmatter_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for ident, name in [("skill-a", "chapter-banner"), ("skill-b", "images"), ("skill-c", "'4629'")]:
                path = root / ident
                path.mkdir()
                (path / "SKILL.md").write_text(f"---\nname: {name}\n---\n")
            names = module.available_skills(root)
            self.assertEqual(names, {"banner", "images", "4629"})
            result = module.plan("/images /banner /Perfect /4629", names)
            self.assertEqual(result["execution_order"], ["banner", "images", "4629"])
            self.assertFalse(result["blocked"])

    def test_missing_dependency_report(self):
        result = module.plan("/images", {"images"})
        self.assertTrue(result["blocked"])
        self.assertEqual(result["missing_dependencies"], ["banner"])

    def test_quote_and_numeric_date(self):
        self.assertEqual(module.plan('"/images" “/banner” /4629 /2026')["requested"], ["4629"])

    def test_cycle_rejected(self):
        old = dict(module.DEPENDENCIES)
        try:
            module.DEPENDENCIES.update({"alpha": ["beta"], "beta": ["alpha"]})
            with self.assertRaises(ValueError):
                module.plan("/alpha")
        finally:
            module.DEPENDENCIES.clear()
            module.DEPENDENCIES.update(old)

if __name__ == "__main__":
    unittest.main()
