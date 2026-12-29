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
        from recovered_profile_routes import PROFILES as recovered
        from verify_corpus import ROUTES as actual_routes
        static=ast.literal_eval(node.value)
        self.assertFalse(static&set(recovered), 'Recovered profile collides with existing dispatch')
        from new_wave_routes import PROFILES as newwave
        self.assertFalse((static|set(recovered))&set(newwave))
        from third_wave_routes import PROFILES as thirdwave
        self.assertFalse((static|set(recovered)|set(newwave))&set(thirdwave))
        from fourth_wave_routes import PROFILES as fourthwave
        self.assertFalse((static|set(recovered)|set(newwave)|set(thirdwave))&set(fourthwave))
        from fifth_wave_routes import ACTIVE_PROFILES as fifthwave
        self.assertFalse((static|set(recovered)|set(newwave)|set(thirdwave)|set(fourthwave))&set(fifthwave))
        from sixth_wave_routes import PROFILES as sixthwave
        before=static|set(recovered)|set(newwave)|set(thirdwave)|set(fourthwave)|set(fifthwave)
        self.assertFalse(before&set(sixthwave))
        from seventh_wave_routes import PROFILES as seventhwave
        self.assertFalse((before|set(sixthwave))&set(seventhwave))
        from eighth_wave_routes import PROFILES as eighthwave
        self.assertFalse((before|set(sixthwave)|set(seventhwave))&set(eighthwave))
        self.assertEqual(KNOWN_PROFILES,before|set(sixthwave)|set(seventhwave)|set(eighthwave))
        self.assertEqual(actual_routes,KNOWN_PROFILES)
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
