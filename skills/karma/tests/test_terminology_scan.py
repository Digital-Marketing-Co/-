import itertools
import json
import unittest

from terminology_scan import RULE, replacement, scan


class TerminologyTest(unittest.TestCase):
    def test_every_ascii_case_permutation_without_a_list(self):
        assertions = 0
        for base in ("skill", "skills"):
            for combo in itertools.product(*(tuple({c, c.upper()}) for c in base)):
                token = "".join(combo)
                with self.subTest(token=token):
                    r = scan([{"id": "label", "kind": "display", "text": token}])
                    self.assertEqual(r["rule"], RULE)
                    self.assertEqual(r["match_count"], 1)
                    self.assertEqual(r["findings"][0]["range"], [0, len(token)])
                    self.assertEqual(r["findings"][0]["suggested"].lower(),
                                     "function" if base == "skill" else "functions")
                assertions += 1
        self.assertEqual(assertions, 96)

    def test_casing_and_boundaries(self):
        self.assertEqual([replacement(x) for x in ("skill", "Skill", "SKILLS", "sKiLlS")],
                         ["function", "Function", "FUNCTIONS", "Functions"])
        r = scan([{"id": "body", "kind": "display",
                   "text": "skillset upskill _Skills Skill2 éskills skillsé ſkill (Skill) Skills-based"}])
        self.assertEqual([f["suggested"] for f in r["findings"]], ["Function", "Functions"])

    def test_protected_and_no_raw_input_in_findings(self):
        records = [{"id": "help", "kind": "display", "text": "Sensitive placeholder Skill"},
                   {"id": "path", "kind": "protected", "text": "skills/karma/SKILL.md"}]
        r = scan(records)
        self.assertEqual(scan(records), r)
        self.assertEqual(r["scanned"], 1)
        self.assertEqual(r["protected_skipped"], 1)
        self.assertEqual(r["match_count"], 1)
        self.assertNotIn("Sensitive placeholder", json.dumps(r))
        self.assertNotIn("SKILL.md", json.dumps(r))
        records[0]["text"] = "Different placeholder Skill"
        self.assertNotEqual(scan(records)["findings"][0]["fingerprint"],
                            r["findings"][0]["fingerprint"])

    def test_invalid_or_duplicate_records_are_rejected(self):
        record = {"id": "x", "kind": "display", "text": "Skill"}
        for bad in ([record, record], [{"id": "x", "kind": "guess", "text": ""}],
                    [{"id": "x", "kind": "display", "text": 1}], [dict(record, extra=1)],
                    [{"id": "bad id", "kind": "display", "text": ""}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                scan(bad)


if __name__ == "__main__":
    unittest.main()
