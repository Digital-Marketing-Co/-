import unittest
from pathlib import Path
from unittest.mock import patch
from scan_orphan_headings import looks_like_heading, scan
from scan_unrendered_ops import scan_text, walk
class RepoGuards(unittest.TestCase):
    def test_orphan(self):
        with patch('scan_orphan_headings.page_count',return_value=1), patch('scan_orphan_headings.page_text',return_value='Paragraph ending.\nChapter 3 Results'):
            self.assertTrue(scan(Path('example.pdf')))
    def test_extraction_failure(self):
        with patch('scan_orphan_headings.page_count',return_value=1), patch('scan_orphan_headings.page_text',side_effect=ValueError('failed')):
            self.assertTrue(scan(Path('example.pdf')))
    def test_math(self):
        for s in ('C_', 'co^', 'x^2', 'p_co^max'):
            self.assertTrue(scan_text('fixture',s,False))
        self.assertFalse(scan_text('fixture','Compiled expression x².',False))
        self.assertFalse(scan_text('fixture','Literal x^2.',True))
    def test_missing(self):
        self.assertTrue(walk(Path('/nonexistent/repository-render-fixture')))
