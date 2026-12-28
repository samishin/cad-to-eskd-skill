"""Actual-byte contract tests for linked assembly specs vs 0288 diagnostic appendix.
No CAD rerun here: independent fixed-route acceptance verifies physical geometry.
"""
from pathlib import Path
import json,tempfile,shutil,sys,copy,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from release_status import registry_snapshot,spec_screen_status,digest,Invalid
from new_wave_routes import PROFILES
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2));return p
class Contract(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
  self.meta={v['sid']:v for v in PROFILES.values() if v['sid'] in ('0280','0281','0282','0283','0288')}
  self.assertEqual(len(self.meta),5)
  self.rows=[]
  for sid,v in self.meta.items():
   for rel,h in v['files'].items():
    p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p);self.assertEqual(digest(p),h)
   leaf=f'examples/hlr-{sid}/';p=v['passport']
   self.rows.append({'id':p['designation'],'profile':p['profile'],'status':'training','step':leaf+f'SPURV-{sid}.step','pdf':leaf+f'SPURV-{sid}.pdf','requirements':leaf+'corpus-passport.json','cad_sha256':p['step_sha256'],'pdf_sha256':p['pdf_sha256'],'requirements_sha256':v['passport_sha256']})
  self.reg=self.root/'registry.json';self.flush()
  spec=read(ROOT/'verification/spec-form2-current.json')
  self.spec={'passed':4,'sheets':[q for q in spec['sheets'] if q['id'][-4:] in ('0280','0281','0282','0283','0288')]}
  self.assertEqual(len(self.spec['sheets']),4);self.report=write(self.root/'spec.json',self.spec)
 def tearDown(self):self.t.cleanup()
 def flush(self):write(self.reg,{'schema':1,'target':500,'sheets':self.rows})
 def snap(self):return registry_snapshot(self.root,self.reg)
 def change_passport(self,sid,changes):
  row=next(x for x in self.rows if x['id'].endswith(sid));p=self.root/row['requirements'];v=read(p);changes(v);write(p,v);row['requirements_sha256']=digest(p);self.flush()
 def test_positive_actual_linked_sources_and_four_specs_only(self):
  s=self.snap();self.assertEqual(spec_screen_status(self.report,s)['passed'],4)
  links=self.meta['0288']['linked_sha256'];self.assertEqual(set(links),{'RAW-0288.step','comparison.pdf'})
  self.assertEqual({k:v for k,v in s['files_sha256'].items() if k.endswith(('RAW-0288.step','comparison.pdf'))},{f'examples/hlr-0288/{k}':v for k,v in links.items()})
 def test_relabel_comparison_as_spec_rejected(self):
  s=self.snap();y=copy.deepcopy(self.spec);v=copy.deepcopy(y['sheets'][0]);v.update(id='СПУРВ.0288',spec_path='examples/hlr-0288/comparison.pdf',spec_sha256=self.meta['0288']['linked_sha256']['comparison.pdf']);y['sheets'].append(v);y['passed']=5
  with self.assertRaises(Invalid):spec_screen_status(write(self.report,y),s)
 def test_removed_assembly_spec_rejected(self):
  s=self.snap();y=copy.deepcopy(self.spec);y['sheets'].pop();y['passed']=3
  with self.assertRaises(Invalid):spec_screen_status(write(self.report,y),s)
 def test_raw_substitution_even_if_resigned_rejected(self):
  raw=self.root/'examples/hlr-0288/RAW-0288.step';raw.write_bytes(raw.read_bytes()+b'\n/* substituted */\n')
  self.change_passport('0288',lambda v:v['linked_sha256'].__setitem__('RAW-0288.step',digest(raw)))
  with self.assertRaises(Invalid):self.snap()
 def test_comparison_substitution_even_if_resigned_rejected(self):
  raw=self.root/'examples/hlr-0288/comparison.pdf';raw.write_bytes(raw.read_bytes()+b'\n% substituted\n')
  self.change_passport('0288',lambda v:v['linked_sha256'].__setitem__('comparison.pdf',digest(raw)))
  with self.assertRaises(Invalid):self.snap()
 def test_postbind_map_cannot_be_removed_0280(self):
  self.change_passport('0280',lambda v:v.pop('linked_sha256'))
  with self.assertRaises(Invalid):self.snap()
 def test_postbind_map_cannot_be_removed_0282(self):
  self.change_passport('0282',lambda v:v.pop('linked_sha256'))
  with self.assertRaises(Invalid):self.snap()
 def test_csv_substitution_even_if_resigned_rejected(self):
  p=self.root/'examples/hlr-0282/occurrences.csv';p.write_bytes(p.read_bytes()+b'\n')
  self.change_passport('0282',lambda v:v['linked_sha256'].__setitem__('occurrences.csv',digest(p)))
  with self.assertRaises(Invalid):self.snap()
if __name__=='__main__':unittest.main()
