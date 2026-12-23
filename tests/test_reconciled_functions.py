"""Regression checks for the reconciled portable Function implementations."""
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"

class ReconciledFunctions(unittest.TestCase):
    def run_checked(self, *args, env=None):
        result = subprocess.run([sys.executable, *map(str,args)], cwd=ROOT,
                                text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_case_alias_and_self_test(self):
        aliases = json.loads((SKILLS / "alias/aliases.json").read_text())["aliases"]
        self.assertEqual(aliases["format"], "case")
        self.assertTrue((SKILLS / "case/SKILL.md").is_file())
        self.run_checked(SKILLS / "case/scripts/format_case.py", "--self-test")

    def test_hierarchy(self):
        self.run_checked(SKILLS / "hierarchy/scripts/hierarchy_check.py", "self-test")

    def test_portable_suites(self):
        for name in ("compression", "latex", "itqe", "images", "karma", "doc"):
            with self.subTest(function=name):
                directory = SKILLS / name
                env = dict(os.environ, PYTHONPATH=str(directory / "scripts"))
                tests = directory / ("scripts" if name == "doc" else "tests")
                self.run_checked("-m", "unittest", "discover", "-s", tests, env=env)

    def test_schemata_preflight_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "output"
            result = subprocess.run([sys.executable, str(SKILLS / "schemata/scripts/cli.py"),
                                     "--preflight", "-o", str(output)], text=True, capture_output=True)
            self.assertIn(result.returncode, (0, 1), result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "BLOCKED" if report["missing"] else "READY")
            self.assertFalse(output.exists())

    def test_schemata_pinned_vocabulary_and_full_preflight(self):
        directory = SKILLS / "schemata"
        ref = directory / "references"
        provenance = json.loads((ref / "vocabulary-provenance.json").read_text())
        for name, metadata in provenance.items():
            self.assertEqual(hashlib.sha256((ref / name).read_bytes()).hexdigest(),
                             metadata["sha256"])
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "output"
            result = subprocess.run([sys.executable, str(directory / "scripts/schemata.py"),
                                     "--preflight", "--output", str(output)],
                                    text=True, capture_output=True)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "BLOCKED" if report["missing"] else "READY")
            self.assertFalse(output.exists())
