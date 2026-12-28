"""The strict evidence reader and actual profile dispatch share the supported set."""
import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from release_status import KNOWN_PROFILES,DRAFT_GENERATORS
class Routes(unittest.TestCase):
    def test_exact_dispatch_set(self):
        tree=ast.parse((ROOT/'scripts/verify_corpus.py').read_text())
        node=next(i for i in tree.body if isinstance(i,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ROUTES' for t in i.targets))
        self.assertEqual(KNOWN_PROFILES,ast.literal_eval(node.value))
    def test_exact_live_cli_set(self):
        tree=ast.parse((ROOT/'scripts/spurv.py').read_text())
        node=next(i for i in tree.body if isinstance(i,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROFILES' for t in i.targets))
        profiles=ast.literal_eval(node.value)
        self.assertEqual(set(profiles),set(DRAFT_GENERATORS)|{'manifold'})
        for k in DRAFT_GENERATORS:
            ref,step,req=profiles[k][1:]
            self.assertTrue((ROOT/'references'/ref).is_file(),k)
            self.assertTrue((ROOT/step).is_file(),k)
            self.assertTrue((ROOT/req).is_file(),k)
if __name__=='__main__':unittest.main()
