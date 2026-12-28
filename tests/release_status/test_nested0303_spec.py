"""Actual Form2 witness and exact document identity checks for one fixed 0303 hierarchy."""
from pathlib import Path
import tempfile,json,copy,sys,importlib.util,unittest
ROOT=Path(__file__).resolve().parents[2]
if __name__=='__main__' and len(sys.argv)>1 and (Path(sys.argv[1])/'scripts').is_dir():
 ROOT=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(ROOT/'scripts'))
local=Path(__file__).with_name('release_status.py');path=local if local.is_file() else ROOT/'scripts/release_status.py'
sp=importlib.util.spec_from_file_location('nestedstatus',path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
read=lambda p:json.loads(Path(p).read_text())
leaf=ROOT/'examples/hlr-0303';raw=read(leaf/'requirements.json');passport=read(leaf/'corpus-passport.json');profile=passport['profile'];sid=passport['designation']
# Actual common Form2 evidence, not synthetic stamp claims.
import fitz
from shared_spec_form2 import check_form2
rows=[]
for w,suff in [('root',''),('A','-A'),('B','-B')]:
 name=f'specification{suff}.pdf';p=leaf/name;ident=raw if w=='root' else raw['subassemblies'][w]
 with fitz.open(p) as doc:e=check_form2(doc[0],ident['designation'],ident['name']+' Спецификация')
 rows.append({'id':sid,'document_designation':ident['designation'],'spec_path':p.relative_to(ROOT).as_posix(),'spec_sha256':m.digest(p),'status':'passed','evidence':e,'release_allowed':False})
snapshot={'details':{sid:{'requirements':passport,'profile_requirements':raw}},'rows':{sid:{'profile':profile,'pdf':f'examples/hlr-0303/SPURV-0303.pdf'}}}
class T(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'report.json';self.x={'passed':3,'sheets':copy.deepcopy(rows)}
 def tearDown(self):self.tmp.cleanup()
 def runx(self):self.p.write_text(json.dumps(self.x,ensure_ascii=False));return m.spec_screen_status(self.p,snapshot)
 def test_three_distinct_docs_pass(self):self.assertEqual(self.runx()['passed'],3)
 def test_flatten_one_child_rejected(self):self.x['sheets'].pop();self.x['passed']=2;self.assertRaises(m.Invalid,self.runx)
 def test_swap_designations_rejected(self):self.x['sheets'][1]['document_designation'],self.x['sheets'][2]['document_designation']=self.x['sheets'][2]['document_designation'],self.x['sheets'][1]['document_designation'];self.assertRaises(m.Invalid,self.runx)
 def test_same_child_designation_rejected(self):self.x['sheets'][2]['document_designation']=self.x['sheets'][1]['document_designation'];self.assertRaises(m.Invalid,self.runx)
 def test_swap_hash_rejected(self):self.x['sheets'][1]['spec_sha256']=self.x['sheets'][2]['spec_sha256'];self.assertRaises(m.Invalid,self.runx)
 def test_root_name_wrong_rejected(self):self.x['sheets'][0]['document_designation']='СПУРВ.0303.100';self.assertRaises(m.Invalid,self.runx)
if __name__=='__main__':unittest.main()
