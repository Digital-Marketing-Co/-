import unittest
from perfect_run import resolve, report, STAGES

class PerfectTests(unittest.TestCase):
    def test_aliases(self):
        for name in ("PERFECT", "Perfect", "4629", "Prfct", "Prf", "Prfc", "Per", "6429"):
            self.assertEqual(resolve("/" + name + "  H{A {B}}"), ("perfect", "  H{A {B}}"))
    def test_continue(self):
        self.assertEqual(resolve("/p"), ("proceed", ""))
        self.assertEqual(resolve("/p PERFECT"), ("proceed", " PERFECT"))
    def test_negative(self):
        for text in ("a perfect day", "perfect weather", '"/4629"', "/perfectly", "/perfect/other"):
            self.assertIsNone(resolve(text))
    def test_missing(self):
        self.assertEqual(report("r", {})["status"], "NOT VERIFIED")
    def test_stale(self):
        r = report("r", {"qa":{"status":"PASS","revision":"old","evidence":"log"}})
        self.assertEqual(r["stages"]["qa"], "BLOCKED")
    def test_two_pass(self):
        records = {s: {"status":"PASS","revision":"r","evidence":"fixture"} for s in STAGES}
        self.assertEqual(report("r", records)["stages"]["vqa"], "BLOCKED")
        for stage in ("qa", "vqa"):
            records[stage]["passes"] = ["first", "second"]
        self.assertEqual(report("r", records)["status"], "REVIEWER ATTESTED")
        self.assertFalse(report("r", records)["independent_execution"])
    def test_bad_status(self):
        with self.assertRaises(ValueError):
            report("r", {"qa":{"status":"maybe"}})

if __name__ == "__main__":
    unittest.main()
