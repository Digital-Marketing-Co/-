import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from clarity import annotate,rules
class ClarityTests(unittest.TestCase):
    def test_plural_case(self):
        r=annotate("word words Word WORD WORDS",{"word":"term"})
        self.assertEqual(r["annotated"],"~~word~~ **term** ~~words~~ **terms** ~~Word~~ **Term** ~~WORD~~ **TERM** ~~WORDS~~ **TERMS**")
        self.assertEqual(r["changed_count"],5)
    def test_ies(self):
        self.assertEqual(annotate("policies",{"policy":"strategy"})["changes"][0]["after"],"strategies")
    def test_boundaries(self):
        self.assertEqual(annotate("password sword word",{"word":"term"})["changed_count"],1)
    def test_protected(self):
        v=annotate("word `word` ```\\nword\\n``` https://x.test/word a@word.com",{"word":"term"})
        self.assertEqual(v["changed_count"],1)
    def test_input_preserved(self):
        s="word words"
        self.assertEqual(annotate(s,{"word":"term"})["original"],s)
    def test_invalid_rules(self):
        for m in ({},{'bad.path':'word'},{'word':'bad/path'}):
            with self.assertRaises(ValueError):rules(m)
    def test_conflict(self):
        with self.assertRaises(ValueError):rules({"cat":"dog","cats":"bird"})
    def test_no_implicit_map(self):
        self.assertEqual(annotate("Functions",{"Skill":"Function"})["changed_count"],0)
    def test_unicode(self):
        self.assertEqual(annotate("Café cafés",{"café":"bistro"})["changed_count"],2)
if __name__ == "__main__": unittest.main()
