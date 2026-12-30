"""Include the portable ADMIRAL cases in the shared repository CI."""
from pathlib import Path
import unittest


def load_tests(loader, tests, pattern):
    return unittest.TestLoader().discover(
        str(Path(__file__).resolve().parents[1] / "skills/admiral/tests"),
        pattern="test_recover_404.py",
    )
