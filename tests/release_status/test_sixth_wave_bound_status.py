"""Actual current authored evidence; read-only metadata negatives, no CAD."""
import unittest,sys,tempfile,json,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import release_status as rs
from sixth_wave_routes import PROFILES
class Sixth(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.reg=ROOT/'examples/corpus-v1.json';cls.snap=rs.registry_snapshot(ROOT,cls.reg);cls.v=ROOT/'verification';cls.spec=rs.read(cls.v/'spec-form2-current.json');cls.ann=rs.read(cls.v/'training-current.json');cls.p=next(v for v in PROFILES.values()if v['sid']=='0354')
 def test_actual_current_status_and_receipt(self):
  self.assertEqual(self.snap['rows']['СПУРВ.0354']['status'],'training');self.assertEqual(rs.spec_screen_status(self.v/'spec-form2-current.json',self.snap)['passed'],len(self.spec['sheets']));self.assertEqual(rs.current_terminal_annotation_receipt(ROOT,self.ann)['status'],'CURRENT_LOCAL_TERMINAL_REGENERATION_RECEIPT')
 def test_0064_complete_exact_inventory_then_pdf_mutation(self):
  import shutil,terminal_transition_gate as tt
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);leaf=root/'examples/hlr-0064';shutil.copytree(ROOT/'examples/hlr-0064',leaf)
   transition=tt.BINDINGS['0064']['transition'];q=root/transition;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/transition,q)
   self.assertEqual(tt.validate(root,'0064')['designation'],'СПУРВ.0064')
   p=leaf/'SPURV-0064.pdf';p.write_bytes(p.read_bytes()+b'\n% mutation')
   with self.assertRaisesRegex(ValueError,'terminal exact complete leaf mismatch 0064'):tt.validate(root,'0064')
 def test_pending_rejected(self):
  v=self.p['status'];self.p['status']='AUTHOR_PENDING'
  try:
   with self.assertRaises(rs.Invalid):rs.registry_snapshot(ROOT,self.reg)
  finally:self.p['status']=v
 def test_missing_fixed_source_inventory_rejected(self):
  files=self.p['files'];self.p['files']={k:v for k,v in files.items()if not k.endswith('/drawing.py')}
  try:
   with self.assertRaises(ValueError):rs.registry_snapshot(ROOT,self.reg)
  finally:self.p['files']=files
 def spec_mutation(self,modify):
  q=copy.deepcopy(self.spec);modify(q)
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'spec.json';p.write_text(json.dumps(q));
   with self.assertRaises(rs.Invalid):rs.spec_screen_status(p,self.snap)
 def test_wrong_document_designation(self):
  self.spec_mutation(lambda q:next(v for v in q['sheets']if v['id']=='СПУРВ.0369').__setitem__('document_designation','СПУРВ.0369.001'))
 def test_missing_spec(self):
  self.spec_mutation(lambda q:q['sheets'].remove(next(v for v in q['sheets']if v['id']=='СПУРВ.0357')))
 def test_extra_detail_not_spec(self):
  def extra(q):
   a=copy.deepcopy(next(v for v in q['sheets']if v['id']=='СПУРВ.0369'));a['spec_path']='examples/hlr-0369/P1.pdf';q['sheets'].append(a);q['passed']+=1
  self.spec_mutation(extra)
 def test_0373_detail_is_not_specification(self):
  def extra(q):
   a=copy.deepcopy(next(v for v in q['sheets']if v['id']=='СПУРВ.0373'));a['spec_path']='examples/hlr-0373/P3.pdf';q['sheets'].append(a);q['passed']+=1
  self.spec_mutation(extra)
 def test_exact_paper_width_json_roundtrip(self):
  from pdf_paper_line_width_screen import screen
  for sid in ('0334','0348','0351','0373'):
   leaf=ROOT/f'examples/hlr-{sid}';pdf=leaf/f'SPURV-{sid}.pdf';stored=rs.read(leaf/'paper-width-screen.json')
   if sid=='0373':actual={q.stem:screen(q)for q in [pdf,leaf/'specification.pdf',*[leaf/f'P{i}.pdf'for i in range(1,4)]]}
   else:
    actual=[screen(q)for q in([pdf,leaf/'specification.pdf']if sid=='0348'else[pdf])];stored=stored if isinstance(stored,list)else[stored]
   self.assertEqual(json.loads(json.dumps(actual)),stored,sid)
 def test_stale_0059_receipt(self):
  with self.assertRaises(rs.Invalid):rs.current_terminal_annotation_receipt(ROOT,self.ann,self.v/'preview31-training-bundle-check-historical.json')
 def test_missing_regeneration_flag(self):
  q=rs.read(self.v/'training-current-bundle-check.json');next(v for v in q['documents']if v['id']=='0059')['exact_temp_regenerate_exit_code']=2
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'receipt.json';p.write_text(json.dumps(q));
   with self.assertRaises(rs.Invalid):rs.current_terminal_annotation_receipt(ROOT,self.ann,p)
if __name__=='__main__':unittest.main()
