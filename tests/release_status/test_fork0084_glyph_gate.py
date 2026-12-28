"""One fixed actual-byte passport rebind, 5 targeted negatives and exact positive."""
from pathlib import Path
import tempfile,shutil,json,sys,copy,unittest,importlib.util
ROOT=Path(__file__).resolve().parents[2]
if __name__=='__main__' and len(sys.argv)>1 and (Path(sys.argv[1])/'scripts').is_dir():ROOT=Path(sys.argv.pop(1)).resolve()
local=Path(__file__).with_name('fork0084_glyph_gate.py');path=local if local.is_file() else ROOT/'scripts/fork0084_glyph_gate.py'
sp=importlib.util.spec_from_file_location('fixed0084',path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
class C(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.leaf=self.root/'examples/hlr-0084';self.leaf.mkdir(parents=True)
  for n in ('SPURV-0084.step','SPURV-0084.pdf','requirements.json','corpus-passport.json','report.json'):
   src=ROOT/'verification/datum-correction-0084/prior-glyph'/n if n in ('SPURV-0084.pdf','corpus-passport.json','report.json') else ROOT/'examples/hlr-0084'/n
   shutil.copyfile(src,self.leaf/n)
  self.v=self.root/'verification';self.v.mkdir()
  for n in ['0084-roughness-accepted.pdf']+[v[0] for v in m.PROOFS.values()]:shutil.copyfile(ROOT/'verification'/n,self.v/n)
  self.p=json.loads((self.leaf/'corpus-passport.json').read_text());self.base={k:v for k,v in self.p.items() if k not in ('supersedes_pdf_sha256','visual_readability_review')}
 def tearDown(self):self.tmp.cleanup()
 def check(self):return m.validate(self.root,self.leaf,self.leaf/'SPURV-0084.step',self.leaf/'SPURV-0084.pdf',self.leaf/'requirements.json',self.p,self.base)
 def test_actual_positive(self):self.assertEqual(self.check(),self.p)
 def test_forged_predecessor(self):self.p['supersedes_pdf_sha256']='0'*64;self.assertRaises(ValueError,self.check)
 def test_wrong_report_count(self):
  p=self.leaf/'report.json';x=json.loads(p.read_text());x['mutations_rejected'].pop();p.write_text(json.dumps(x));self.assertRaises(ValueError,self.check)
 def test_wrong_proof_even_resigned(self):
  p=self.v/m.PROOFS['physical_locality_report_sha256'][0];x=json.loads(p.read_text());x['nonlocal_pixel_differences']=1;p.write_text(json.dumps(x));q=self.leaf/'report.json';a=json.loads(q.read_text());a['glyph_correction']['physical_locality_report_sha256']=m.sha(p);q.write_text(json.dumps(a));self.assertRaises(ValueError,self.check)
 def test_missing_proof(self):(self.v/m.PROOFS['annotation_semantic_compare_sha256'][0]).unlink();self.assertRaises(ValueError,self.check)
 def test_changed_pdf(self):
  p=self.leaf/'SPURV-0084.pdf';p.write_bytes(p.read_bytes()+b'\n% changed\n');self.assertRaises(ValueError,self.check)
if __name__=='__main__':unittest.main()
