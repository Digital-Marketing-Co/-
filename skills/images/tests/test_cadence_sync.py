import unittest
from plan_image_slots import plan_json, word_count
class CadenceTests(unittest.TestCase):
    def test_nested_and_actual_index(self):
        d={'sections':[{'id':'a','title':'Science','paragraphs':['intro','more',{'type':'equation','text':'ignored'}, 'word '*420], 'children':[{'id':'b','title':'Nested','paragraphs':['intro','more','word '*300]}]}]}
        rows=plan_json(d);self.assertEqual([r['slots'] for r in rows],[1,1]);self.assertEqual(rows[0]['anchors'][0]['after_paragraph_index'],3)
    def test_skip(self):
        self.assertTrue(plan_json({'sections':[{'title':'Bibliography','paragraphs':['word '*2000]}]})[0]['skip'])
    def test_unicode(self):
        self.assertEqual(word_count('Über energía naïve'),3)
