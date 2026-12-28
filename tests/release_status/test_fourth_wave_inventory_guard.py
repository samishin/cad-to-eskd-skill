"""Actual copied fixed leaf tests; no CAD invocation. Reject shadowing before import."""
import unittest,tempfile,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from fourth_wave_inventory_guard import validate_leaf,validate_shared
from fourth_wave_routes import PROFILES,SHARED_HELPERS
class T(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.r=Path(self.tmp.name);self.meta=next(x for x in PROFILES.values() if x['sid']=='0317')
  self.leaf=self.r/'examples/hlr-0317';shutil.copytree(ROOT/'examples/hlr-0317',self.leaf,ignore=shutil.ignore_patterns('__pycache__'))
  (self.r/'scripts').mkdir()
  for name in SHARED_HELPERS:shutil.copyfile(ROOT/'scripts'/(name+'.py'),self.r/'scripts'/(name+'.py'))
 def tearDown(self):self.tmp.cleanup()
 def test_positive_actual_copy(self):
  self.assertGreater(validate_leaf(self.r,self.leaf,self.meta)['exact_regular_leaf_members'],10)
  self.assertGreater(validate_shared(self.r,self.leaf,self.meta,SHARED_HELPERS)['shared_helpers_bound'],0)
 def test_unexpected_module(self):
  (self.leaf/'section_geometry.py').write_text('pass\n');self.assertRaises(ValueError,validate_leaf,self.r,self.leaf,self.meta)
 def test_package_shadow(self):
  q=self.leaf/'geometry';q.mkdir();(q/'__init__.py').write_text('pass\n');self.assertRaises(ValueError,validate_leaf,self.r,self.leaf,self.meta)
 def test_symlink(self):
  (self.leaf/'shadow.py').symlink_to(self.leaf/'check.py');self.assertRaises(ValueError,validate_leaf,self.r,self.leaf,self.meta)
 def test_cache_shadow_source(self):
  q=self.leaf/'__pycache__';q.mkdir();(q/'shadow.py').write_text('pass\n');self.assertRaises(ValueError,validate_leaf,self.r,self.leaf,self.meta)
 def test_cache_shadow_bytecode(self):
  q=self.leaf/'__pycache__';q.mkdir();(q/'geometry.cpython-312.pyc').write_bytes(b'unknown bytecode');self.assertRaises(ValueError,validate_leaf,self.r,self.leaf,self.meta)
 def test_expected_source_modified(self):
  (self.leaf/'check.py').write_text('pass\n');self.assertRaises(ValueError,validate_leaf,self.r,self.leaf,self.meta)
 def test_root_shared_modified(self):
  (self.r/'scripts'/'shared_spec_form2.py').write_text('pass\n');self.assertRaises(ValueError,validate_shared,self.r,self.leaf,self.meta,SHARED_HELPERS)
 def test_wrong_import_address(self):
  from types import SimpleNamespace
  self.assertRaises(ValueError,validate_shared,self.r,self.leaf,self.meta,SHARED_HELPERS,{'shared_spec_form2':SimpleNamespace(__file__=str(self.leaf/'check.py'))})
if __name__=='__main__':unittest.main()
