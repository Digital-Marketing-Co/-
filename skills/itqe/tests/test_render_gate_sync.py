import unittest,tempfile,json
from pathlib import Path
from scan_render_gate import check_equation_objects, walk_json, scan_json_file, LATEX_SCAN
class RenderGateTest(unittest.TestCase):
    def test_sibling_resolves(self):
        self.assertTrue(LATEX_SCAN.is_file())
    def test_invalid_or_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.json'; p.write_text('{')
            self.assertTrue(scan_json_file(p))
            self.assertTrue(walk_json(Path(tmp)/'absent'))
    def test_structured_math(self):
        good={'type':'equation','unicode':'x²','itqe':[{'identifier':'x','term':'input','quantity':'symbolic','explanation':'variable'}]}
        hits=[];check_equation_objects(good,'fixture',hits);self.assertFalse(hits)
        good['itqe'][0]['identifier']='x_';check_equation_objects(good,'fixture',hits);self.assertTrue(hits)
