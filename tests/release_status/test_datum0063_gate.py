"""One exact current 0063 passport and targeted proof mutation rejection."""
from pathlib import Path
import sys,tempfile,shutil,json,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'));import datum0063_gate as m
class Current0063(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.leaf=self.root/'examples/hlr-0063';self.leaf.mkdir(parents=True)
  for n in ('SPURV-0063.step','SPURV-0063.pdf','requirements.json','corpus-passport.json','report.json'):shutil.copyfile(ROOT/'examples/hlr-0063'/n,self.leaf/n)
  self.v=self.root/m.ROOT;self.v.mkdir(parents=True)
  for n in m.PROOFS:shutil.copyfile(ROOT/m.ROOT/n,self.v/n)
  self.p=json.loads((self.leaf/'corpus-passport.json').read_text());self.base={k:self.p[k] for k in ('designation','step_sha256','profile_requirements_sha256','manufacturing_release_allowed','profile','pdf_sha256')}
 def tearDown(self):self.tmp.cleanup()
 def check(self):
  q=m.validate(self.root,self.leaf,self.leaf/'SPURV-0063.step',self.leaf/'SPURV-0063.pdf',self.leaf/'requirements.json',self.p,self.base)
  if q!=self.p:raise ValueError('exact passport differs')
  return q
 def test_actual_positive(self):self.assertEqual(self.check(),self.p)
 def test_changed_pdf(self):p=self.leaf/'SPURV-0063.pdf';p.write_bytes(p.read_bytes()+b'\n% mutation');self.assertRaises(ValueError,self.check)
 def test_forged_predecessor(self):self.p['datum_correction_supersedes_pdf_sha256']='0'*64;self.assertRaises(ValueError,self.check)
 def test_missing_locality_proof(self):(self.v/'datum-locality.json').unlink();self.assertRaises(ValueError,self.check)
 def test_forged_annotation_rebind(self):p=self.v/'current-annotation.json';p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
 def test_wrong_report_count(self):p=self.leaf/'report.json';x=json.loads(p.read_text());x['negative_rejections'].pop();p.write_text(json.dumps(x));self.assertRaises(ValueError,self.check)
 def test_stale_bundle_transition(self):p=self.v/'bundle-check-transition.json';p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
if __name__=='__main__':unittest.main()
