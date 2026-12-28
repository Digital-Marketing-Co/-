import concurrent.futures
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import dod

class DODTests(unittest.TestCase):
    def test_aliases(self):
        for command in ("DOD", "@DOD", "/DOD", "dodpredidential", "/dod"):
            self.assertEqual(dod.resolve(command), "dodpredidential")
        for command in ("../dod", "@@DOD", "DOD other", "/unknown"):
            with self.assertRaises(ValueError):
                dod.resolve(command)

    def test_config_exact_types(self):
        dod.validate_config(dod.CONFIG)
        for field, value in (("Unique", True), ("PaidCredits", False), ("OfficialGovernmentAffiliation", True), ("HyperRealistic", 0)):
            with self.assertRaises(ValueError):
                dod.validate_config({**dod.CONFIG, field: value})

    def test_unique_same_seed(self):
        with tempfile.TemporaryDirectory() as path:
            a = dod.build("DOD", path, 17)
            b = dod.build("/DOD", path, 17)
            self.assertNotEqual(a["visualSignature"], b["visualSignature"])
            self.assertNotEqual(a["visual"], b["visual"])
            self.assertEqual(a["visualSignature"], dod.signature(a["visual"]))
            self.assertEqual(len(list(Path(path).iterdir())), 2)

    def test_concurrent_reservation(self):
        with tempfile.TemporaryDirectory() as path, concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: dod.build("DOD", path, 42), range(16)))
            self.assertEqual(len({r["visualSignature"] for r in results}), 16)

    def test_exhaustion(self):
        with tempfile.TemporaryDirectory() as path, patch.object(dod, "reserve", return_value=False):
            with self.assertRaises(RuntimeError):
                dod.build("DOD", path, 1)

    def test_motion(self):
        for permission in ("granted", "denied", "unavailable"):
            self.assertEqual(dod.motion_mode(True, True, permission), "static")
            self.assertEqual(dod.motion_mode(False, False, permission), "static")
        self.assertEqual(dod.motion_mode(False, True, "denied"), "manual")
        self.assertEqual(dod.motion_mode(False, True, "unavailable"), "manual")
        self.assertEqual(dod.motion_mode(False, True, "granted"), "orientation")

    def test_holoverse_contract(self):
        skill = (dod.ROOT / "holoverse/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("foreground", skill)
        self.assertIn("DODpredidential", skill)
        with tempfile.TemporaryDirectory() as path:
            result = dod.build("@DOD", path, 3)
            h = result["holoverse"]
            self.assertEqual(h["layer"], "foreground")
            self.assertEqual(h["motion"], "static")
            self.assertEqual(h["pointerEvents"], "none")
            self.assertTrue(h["staticContentParity"] and h["manualControls"] and h["preserveExistingRealms"])
            self.assertFalse(h["enabledByDefault"] or h["flash"] or h["requestPermissionOnLoad"])
            self.assertEqual(result["education"]["claims"], [])
            self.assertFalse(result["configuration"]["OfficialGovernmentAffiliation"])
            self.assertIn("nonhuman", result["visual"]["subject"])

    def test_reject_non_integer_seed(self):
        with tempfile.TemporaryDirectory() as path:
            for seed in ("person name", True, 1.5):
                with self.assertRaises(ValueError):
                    dod.build("DOD", path, seed)
            self.assertEqual(list(Path(path).iterdir()), [])

if __name__ == "__main__":
    unittest.main()
