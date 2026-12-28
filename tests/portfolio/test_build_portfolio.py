import hashlib,json,tempfile,unittest,sys
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from build_portfolio import build
from release_status import registry_snapshot,parallel_snapshot,digest,Invalid
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False));return p
class Test(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);d=self.root/'examples';d.mkdir()
  step=d/'source.step';step.write_text('fixture only')
  pdf=d/'drawing.pdf';doc=fitz.open();p=doc.new_page(width=841.89,height=595.28);p.insert_text((20,30),'fixture only');doc.save(pdf);doc.close()
  req=write(d/'requirements.json',{'designation':'СПУРВ.0001','step_sha256':digest(step),'manufacturing_release_allowed':False})
  self.row={'id':'СПУРВ.0001','profile':'flange','status':'training','step':'examples/source.step','pdf':'examples/drawing.pdf','requirements':'examples/requirements.json','cad_sha256':digest(step),'pdf_sha256':digest(pdf),'requirements_sha256':digest(req)}
  m=write(d/'corpus-v1.json',{'schema':1,'target':500,'sheets':[self.row]})
  snap=parallel_snapshot(self.root,registry_snapshot(self.root,m)['rows']);self.rep=self.root/'report.json';self.spec=self.root/'spec.json'
  write(self.rep,{'manufacturing_release_allowed':False,'manifest_sha256':digest(m),'source_snapshot_sha256':hashlib.sha256(json.dumps(snap,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'source_snapshot_file_count':len(snap),'verified_training_sheets':1,'sheets':[self.row|{'status':'passed'}]});write(self.spec,{'passed':0,'sheets':[]})
  self.out=self.root/'out.pdf';self.proof=self.root/'proof.json'
 def tearDown(self):self.t.cleanup()
 def run_build(self):return build(self.root,self.out,self.proof,self.rep,self.spec)
 def test_preserve_page_and_fail_no_overwrite(self):
  r=self.run_build();self.assertEqual(r['pages'],1);self.assertFalse(r['manufacturing_release_allowed']);self.assertTrue(r['sources'][0]['same_physical_page_and_raster'])
  with self.assertRaises(ValueError):self.run_build()
 def test_changed_source_rejected(self):
  (self.root/self.row['pdf']).write_bytes(b'wrong')
  with self.assertRaises((ValueError,Invalid)):self.run_build()
  self.assertFalse(self.out.exists());self.assertFalse(self.proof.exists())
 def test_report_partial(self):
  v=json.loads(self.rep.read_text());v['sheets']=[];write(self.rep,v)
  with self.assertRaises(ValueError):self.run_build()
 def nested_fixture(self):
  d=self.root/'examples';self.row['profile']='nested_stepped_sliding_carriage_assembly'
  req=d/'requirements.json';v=json.loads(req.read_text());links={};specs=[]
  for prefix,kind,designation in (('','specification','СПУРВ.0001'),('subassembly-','subassembly_specification','СПУРВ.0001.100')):
   q=d/(prefix+'specification.pdf');doc=fitz.open();p=doc.new_page(width=595,height=842);p.insert_text((20,30),'fixture only '+prefix);doc.save(q);doc.close()
   c=d/(prefix+'specification.csv');c.write_text('fixture only')
   links[q.name]=digest(q);links[c.name]=digest(c)
   specs.append({'id':self.row['id'],'document_designation':designation,'spec_path':q.relative_to(self.root).as_posix(),'spec_sha256':digest(q),'status':'passed','release_allowed':False})
  v['linked_sha256']=links;write(req,v);self.row['requirements_sha256']=digest(req)
  m=write(d/'corpus-v1.json',{'schema':1,'target':500,'sheets':[self.row]})
  snap=parallel_snapshot(self.root,registry_snapshot(self.root,m)['rows'])
  write(self.rep,{'manufacturing_release_allowed':False,'manifest_sha256':digest(m),'source_snapshot_sha256':hashlib.sha256(json.dumps(snap,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'source_snapshot_file_count':len(snap),'verified_training_sheets':1,'sheets':[self.row|{'status':'passed'}]})
  write(self.spec,{'passed':2,'sheets':specs})
  return specs
 def test_two_independent_nested_specs_are_not_extra_drawings(self):
  self.nested_fixture();r=self.run_build();self.assertEqual((r['drawings'],r['specifications'],r['pages']),(1,2,3))
  self.assertEqual([x['kind'] for x in r['sources']],['drawing','specification','subassembly_specification'])
 def test_nested_missing_spec_rejected(self):
  specs=self.nested_fixture();write(self.spec,{'passed':1,'sheets':specs[:1]})
  with self.assertRaises(ValueError):self.run_build()
 def test_nested_must_have_distinct_designation(self):
  specs=self.nested_fixture();specs[1]['document_designation']='СПУРВ.0001';write(self.spec,{'passed':2,'sheets':specs})
  with self.assertRaises(ValueError):self.run_build()
if __name__=='__main__':unittest.main()
