import tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import compress
class ArchiveScope(unittest.TestCase):
    def test_7z_scoped_invocation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/'payload';src.mkdir()
            with patch('compress.which',return_value='7z'), patch('compress.subprocess.run') as run:
                compress.pack(src,p/'out.7z','7z','maximum')
                run.assert_called_once()
                self.assertEqual(run.call_args.kwargs['cwd'],src)
                self.assertTrue(run.call_args.kwargs['check'])
                self.assertEqual(run.call_args.args[0][-1],'.')
    def test_zip_roundtrip_only_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/'payload';src.mkdir()
            (p/'private.txt').write_text('not in archive')
            (src/'data.txt').write_bytes(b'fixture')
            out=compress.pack(src,p/'out.zip','zip','default')
            with zipfile.ZipFile(out) as z:
                self.assertEqual(z.namelist(),['data.txt'])
                self.assertEqual(z.read('data.txt'),b'fixture')
