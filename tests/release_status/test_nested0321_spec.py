"""Actual Form2 witness and exact document identity checks for fixed 0321 hierarchy."""
from pathlib import Path
import tempfile,json,copy,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import release_status as m,fitz
from shared_spec_form2 import check_form2
read=lambda p:json.loads(Path(p).read_text())
leaf=ROOT/'examples/hlr-0321';raw=read(leaf/'requirements.json');passport=read(leaf/'corpus-passport.json');profile=passport['profile'];sid=passport['designation']
rows=[]
for suff,ident in [('',raw),('-A',raw['subassembly'])]:
 p=leaf/f'specification{suff}.pdf'
 with fitz.open(p) as doc:e=check_form2(doc[0],ident['designation'],ident['name']+' Спецификация')
 rows.append({'id':sid,'document_designation':ident['designation'],'spec_path':p.relative_to(ROOT).as_posix(),'spec_sha256':m.digest(p),'status':'passed','evidence':e,'release_allowed':False})
snapshot={'details':{sid:{'requirements':passport,'profile_requirements':raw}},'rows':{sid:{'profile':profile,'pdf':'examples/hlr-0321/SPURV-0321.pdf'}}}
class T(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'report.json';self.x={'passed':2,'sheets':copy.deepcopy(rows)}
 def tearDown(self):self.tmp.cleanup()
 def runx(self):self.p.write_text(json.dumps(self.x,ensure_ascii=False));return m.spec_screen_status(self.p,snapshot)
 def test_two_distinct_docs_pass(self):self.assertEqual(self.runx()['passed'],2)
 def test_flatten_child_rejected(self):self.x['sheets'].pop();self.x['passed']=1;self.assertRaises(m.Invalid,self.runx)
 def test_wrong_designation_rejected(self):self.x['sheets'][1]['document_designation']=sid;self.assertRaises(m.Invalid,self.runx)
 def test_swap_hash_rejected(self):self.x['sheets'][1]['spec_sha256']=self.x['sheets'][0]['spec_sha256'];self.assertRaises(m.Invalid,self.runx)
 def test_root_name_wrong_rejected(self):self.x['sheets'][0]['document_designation']=sid+'.100';self.assertRaises(m.Invalid,self.runx)
if __name__=='__main__':unittest.main()
