"""Run DOD adapter regressions in the repository's normal CI suite."""
from pathlib import Path
import subprocess
import sys
import unittest

class DODAdapterTests(unittest.TestCase):
    def test_adapter_suite(self):
        root = Path(__file__).resolve().parents[1]
        run = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s",
             str(root / "skills/dodpredidential/scripts"), "-p", "test_*.py", "-v"],
            cwd=root, capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("Ran 8 tests", run.stderr)

if __name__ == "__main__":
    unittest.main()
