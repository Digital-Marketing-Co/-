import pathlib
import tempfile
import unittest
from karma_ledger import append,verify,make_checkpoint

class LedgerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=pathlib.Path(self.tmp.name);self.path=self.base/'events.jsonl'
 def tearDown(self):self.tmp.cleanup()
 def test_roundtrip(self):
  append(self.path,{'status':'OBSERVED','category':'visual'});append(self.path,{'status':'VERIFIED'})
  self.assertEqual(verify(self.path)['events'],2)
 def test_mutation(self):
  append(self.path,{'observed':'before'})
  self.path.write_text(self.path.read_text().replace('before','after'))
  with self.assertRaises(ValueError):verify(self.path)
 def test_checkpoint(self):
  append(self.path,{'status':'OBSERVED'})
  c=self.base/'check.json';make_checkpoint(self.path,c)
  self.assertEqual(verify(self.path,c)['checkpoint'],'MATCH')
  self.path.write_text('')
  with self.assertRaises(ValueError):verify(self.path,c)
 def test_reject_checkpoint_replacement(self):
  make_checkpoint(self.path,self.base/'check.json')
  with self.assertRaises(ValueError):make_checkpoint(self.path,self.base/'check.json')
 def test_redaction(self):
  append(self.path,{'token':'ABC','cookie':'COOKIE','observed':'password=XYZ bearer SECRET'})
  s=self.path.read_text();self.assertNotIn('ABC',s);self.assertNotIn('COOKIE',s);self.assertNotIn('XYZ',s);self.assertNotIn('SECRET',s)
 def test_invalid_status(self):
  with self.assertRaises(ValueError):append(self.path,{'status':'FAKE'})
 def test_invalid_payload(self):
  with self.assertRaises(ValueError):append(self.path,[])
 def test_size_limit(self):
  with self.assertRaises(ValueError):append(self.path,{'blob':['0123456789']*10000})
 def test_symlink(self):
  real=self.base/'real';real.write_text('')
  self.path.symlink_to(real)
  with self.assertRaises(ValueError):append(self.path,{})
 def test_digest(self):
  event=append(self.path,{'event_digest':'spoof','sequence':100})
  self.assertEqual(event['sequence'],1)
  self.assertEqual(verify(self.path)['events'],1)
 def test_empty(self):self.assertEqual(verify(self.path)['events'],0)
 def test_truncated_line(self):
  append(self.path,{});self.path.write_text(self.path.read_text()[:-4])
  with self.assertRaises(ValueError):verify(self.path)
if __name__=='__main__':unittest.main()

class SecurityAndPerformanceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=pathlib.Path(self.tmp.name);self.path=self.base/'events.jsonl'
 def tearDown(self):self.tmp.cleanup()
 def test_batch(self):
  from karma_ledger import append_batch
  values=append_batch(self.path,[{'status':'OBSERVED','n':n} for n in range(250)])
  self.assertEqual(len(values),250);self.assertEqual(verify(self.path)['events'],250)
 def test_batch_invalid_is_atomic(self):
  from karma_ledger import append_batch
  with self.assertRaises(ValueError):append_batch(self.path,[{}, {'status':'BAD'}])
  self.assertEqual(verify(self.path)['events'],0)
 def test_missing_newline(self):
  append(self.path,{})
  self.path.write_bytes(self.path.read_bytes().rstrip(b'\n'))
  with self.assertRaises(ValueError):verify(self.path)
 def test_hardlink_rejected(self):
  append(self.path,{})
  alias=self.base/'alias';__import__('os').link(self.path,alias)
  with self.assertRaises(ValueError):verify(self.path)
 def test_nested_limit(self):
  value={}
  for _ in range(20):value={'sub':value}
  with self.assertRaises(ValueError):append(self.path,value)
 def test_checkpoint_consistency(self):
  append(self.path,{})
  make_checkpoint(self.path,self.base/'check.json')
  self.assertEqual(verify(self.path,self.base/'check.json')['checkpoint'],'MATCH')
 def test_batch_two_passes(self):
  from karma_ledger import append_batch
  append_batch(self.path,[{'category':'security'} for _ in range(70)])
  self.assertEqual(verify(self.path),verify(self.path))
