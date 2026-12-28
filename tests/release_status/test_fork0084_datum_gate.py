"""Current fixed 0084 correction chain and scoped legacy PDF-binding negatives."""
from pathlib import Path
import sys,tempfile,shutil,json,unittest,subprocess
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import fork0084_datum_gate as m
class Current0084(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.leaf=self.root/'examples/hlr-0084';self.leaf.mkdir(parents=True)
  for n in ('SPURV-0084.step','SPURV-0084.pdf','requirements.json','corpus-passport.json','report.json'):shutil.copyfile(ROOT/'examples/hlr-0084'/n,self.leaf/n)
  self.v=self.root/'verification';self.v.mkdir();self.proof=self.root/m.ROOT;shutil.copytree(ROOT/m.ROOT,self.proof)
  for n in ['0084-roughness-accepted.pdf']+[v[0] for v in m.old.PROOFS.values()]:shutil.copyfile(ROOT/'verification'/n,self.v/n)
  self.p=json.loads((self.leaf/'corpus-passport.json').read_text());self.base={k:v for k,v in self.p.items() if k not in ('supersedes_pdf_sha256','visual_readability_review')}
 def tearDown(self):self.tmp.cleanup()
 def check(self):return m.validate(self.root,self.leaf,self.leaf/'SPURV-0084.step',self.leaf/'SPURV-0084.pdf',self.leaf/'requirements.json',self.p,self.base)
 def test_actual_positive(self):self.assertEqual(self.check(),self.p)
 def test_forged_predecessor(self):self.p['supersedes_pdf_sha256']='0'*64;self.assertRaises(ValueError,self.check)
 def test_changed_pdf(self):p=self.leaf/'SPURV-0084.pdf';p.write_bytes(p.read_bytes()+b'\n% mutation');self.assertRaises(ValueError,self.check)
 def test_missing_current_proof(self):(self.proof/m.PROOFS['physical_locality_report_sha256'][0]).unlink();self.assertRaises(ValueError,self.check)
 def test_stale_annotation_proof(self):p=self.proof/m.PROOFS['training_transition'][0];p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
 def test_wrong_report_count(self):p=self.leaf/'report.json';x=json.loads(p.read_text());x['mutations_rejected'].pop();p.write_text(json.dumps(x));self.assertRaises(ValueError,self.check)
 def test_prior_proof_changed(self):p=self.proof/'prior-glyph/report.json';p.write_bytes(p.read_bytes()+b' ');self.assertRaises(ValueError,self.check)
class LegacyExactPDF(unittest.TestCase):
 def test_changed_PDF_rejected_for_four_new_exact_legacy_bindings(self):
  import occt_reference_pair as a
  for sid in ('0064','0067','0075','0078'):
   with self.subTest(sid=sid),tempfile.TemporaryDirectory() as td:
    r=Path(td);leaf=r/f'examples/hlr-{sid}';leaf.mkdir(parents=True)
    for n in (f'SPURV-{sid}.step',f'SPURV-{sid}.pdf','requirements.json','corpus-passport.json'):shutil.copyfile(ROOT/f'examples/hlr-{sid}'/n,leaf/n)
    pdf=leaf/f'SPURV-{sid}.pdf';pdf.write_bytes(pdf.read_bytes()+b'\n% changed\n');p=leaf/'corpus-passport.json';profile=json.loads(p.read_text())['profile']
    # 0064 now fails at the stronger exact complete terminal inventory before the older PDF-only binding.
    expected='terminal exact complete leaf mismatch 0064' if sid=='0064' else 'Не совпала привязка'
    with self.assertRaisesRegex(ValueError,expected):a.audit(r,profile,leaf/f'SPURV-{sid}.step',pdf,p)
if __name__=='__main__':unittest.main()
