"""One exact current 0065 composite correction; no arbitrary passport changes."""
from pathlib import Path
import sys,tempfile,shutil,json,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'));import datum0065_glyph_gate as m
class Current0065(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.leaf=self.root/'examples/hlr-0065';self.leaf.mkdir(parents=True)
  for n in ('SPURV-0065.step','SPURV-0065.pdf','requirements.json','corpus-passport.json','report.json'):shutil.copyfile(ROOT/'examples/hlr-0065'/n,self.leaf/n)
  self.v=self.root/m.ROOT
  for n in m.PROOFS:p=self.v/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/m.ROOT/n,p)
  self.p=json.loads((self.leaf/'corpus-passport.json').read_text());self.base={k:self.p[k] for k in ('designation','step_sha256','profile_requirements_sha256','manufacturing_release_allowed','profile')}
 def tearDown(self):self.tmp.cleanup()
 def check(self):
  q=m.validate(self.root,self.leaf,self.leaf/'SPURV-0065.step',self.leaf/'SPURV-0065.pdf',self.leaf/'requirements.json',self.p,self.base)
  if q!=self.p:raise ValueError('exact passport differs')
  return q
 def test_actual_positive(self):self.assertEqual(self.check(),self.p)
 def test_changed_pdf(self):p=self.leaf/'SPURV-0065.pdf';p.write_bytes(p.read_bytes()+b'\n% mutation');self.assertRaises(ValueError,self.check)
 def test_forged_predecessor(self):self.p['supersedes_pdf_sha256']='0'*64;self.assertRaises(ValueError,self.check)
 def test_missing_locality_proof(self):(self.v/'proof/0065-glyph-locality.json').unlink();self.assertRaises(ValueError,self.check)
 def test_forged_annotation_rebind(self):p=self.v/'current-annotation.json';p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
 def test_wrong_report_count(self):p=self.leaf/'report.json';x=json.loads(p.read_text());x['mutations_rejected'].pop();p.write_text(json.dumps(x));self.assertRaises(ValueError,self.check)
 def test_stale_prior_datum_proof(self):p=self.v/'prior-datum/report.json';p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
 def test_stale_composite_transition(self):p=self.v/'proof/0065-training-transition.json';p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
if __name__=='__main__':unittest.main()
