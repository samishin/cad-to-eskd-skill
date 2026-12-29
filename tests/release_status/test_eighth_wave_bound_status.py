"""Light actual staged source tests, no CAD."""
import unittest,sys,tempfile,json,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import release_status as rs
from eighth_wave_routes import PROFILES
from eighth_wave_inventory_guard import validate_leaf
class Eighth(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.reg=ROOT/'examples/corpus-v1.json';cls.snap=rs.registry_snapshot(ROOT,cls.reg);cls.p=next(x for x in PROFILES.values()if x['sid']=='0394')
 def test_actual_fixed_rows(self):
  self.assertTrue({'СПУРВ.'+x['sid'] for x in PROFILES.values()}<=set(self.snap['rows']))
  self.assertTrue(all(not x['linked_sha256'] and not x['passport']['manufacturing_release_allowed'] for x in PROFILES.values()))
 def test_pending_rejected(self):
  v=self.p['status'];self.p['status']='AUTHOR_PENDING'
  try:
   with self.assertRaises(rs.Invalid):rs.registry_snapshot(ROOT,self.reg)
  finally:self.p['status']=v
 def test_missing_fixed_source_inventory_rejected(self):
  v=self.p['files'];self.p['files']={k:h for k,h in v.items()if not k.endswith('/drawing.py')}
  try:
   with self.assertRaises(ValueError):rs.registry_snapshot(ROOT,self.reg)
  finally:self.p['files']=v
 def test_extra_source_rejected(self):
  import shutil
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);leaf=root/'examples/hlr-0394';shutil.copytree(ROOT/'examples/hlr-0394',leaf)
   self.assertTrue(validate_leaf(root,leaf,self.p)['exact_regular_leaf_members'])
   (leaf/'unknown.py').write_text('pass')
   with self.assertRaises(ValueError):validate_leaf(root,leaf,self.p)
 def test_current_0027_actual_annotation_receipts(self):
  from pathlib import Path
  t=rs.read(ROOT/'verification/annotation-0027-width-transition.json');a=rs.read(ROOT/'verification/training-current.json');self.assertEqual(t['new_training_sha256'],rs.digest(ROOT/'verification/training-current.json'));self.assertEqual(t['new_receipt_sha256'],rs.digest(ROOT/'verification/training-current-bundle-check.json'));self.assertEqual(len(t['other_7_exact']),7);self.assertEqual(len(t['negative_cases']),14);self.assertTrue(all(x['rejected'] for x in t['negative_cases']));self.assertEqual(rs.annotation_status(ROOT/'verification/training-current.json',ROOT,self.snap)['bundle_hash_verified_count'],9)
  for n in ('assembly','spec'):
   x=next(x for x in a['samples']if x['id']==n);self.assertEqual(x['bundle_path'],t['documents'][n]['new_bundle_path']);self.assertEqual(t['documents'][n]['exact_temp_regenerate_exit_code'],0)
 def test_current_chain_transition_source_binding(self):
  from eighth_wave_inventory_guard import validate_external
  for sid in ('0408','0409'):
   m=next(x for x in PROFILES.values()if x['sid']==sid);e=ROOT/'verification/eighth-wave-author-source'/sid;self.assertTrue(validate_external(ROOT,m)['exact_external_proof_files']);self.assertNotEqual(rs.digest(e/('baseline-'+sid+'.pdf')),m['passport']['pdf_sha256']);self.assertEqual(rs.digest(ROOT/'examples'/('hlr-'+sid)/('SPURV-'+sid+'.step')),m['passport']['step_sha256']);self.assertEqual(json.loads((e/'baseline-passport.json').read_text())['profile_requirements_sha256'],m['raw_requirements_sha256'])
 def test_last_pair_exact_declared_revision_transition(self):
  for sid in ('0412','0413'):
   m=next(x for x in PROFILES.values()if x['sid']==sid);p=ROOT/'examples'/('hlr-'+sid);a=rs.read(p/'source-requirements.json');b=rs.read(p/'requirements.json');self.assertEqual(rs.digest(p/'source-requirements.json'),m['source_original_sha256']);self.assertEqual(a['revision'],'SOURCE-PLAN-01');a['revision']='01'
   if sid=='0412':a['authority']['status']='authorial_educational_geometry_only'
   else:a['source_transition']=b['source_transition']
   self.assertEqual(a,b);self.assertFalse(b['manufacturing_release_allowed'])
if __name__=='__main__':unittest.main()
