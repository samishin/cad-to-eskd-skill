"""Fixed individually controlled symmetric pair vs explicit group semantics, §5.19/5.17.
No arbitrary CAD/PDF inference. Unknown authority does not approve any data.
"""
import copy,unittest
AUTH={"mode":"individual","targets":{"LEFT":{"symbol":"perpendicularity","value":"0,04","datum":"A"},"RIGHT":{"symbol":"perpendicularity","value":"0,04","datum":"A"}}}
OBS={"frames":[{"address":"LEFT",**AUTH["targets"]["LEFT"]},{"address":"RIGHT",**AUTH["targets"]["RIGHT"]}]}
def check(a,o):
    if not isinstance(a,dict) or a.get("mode")!="individual" or set(a.get("targets",{}))!={"LEFT","RIGHT"}:raise ValueError("unapproved scope")
    if set(o)!={"frames"} or not isinstance(o["frames"],list) or len(o["frames"])!=2:raise ValueError("individually addressed frames required")
    frames={}
    for x in o["frames"]:
        if set(x)!={"address","symbol","value","datum"} or x["address"] in frames:raise ValueError("one frame per address")
        frames[x["address"]]={k:v for k,v in x.items() if k!="address"}
    if frames!=a["targets"]:raise ValueError("address/requirement mismatch")
    return "PASS_MODEL_ONLY"
class Test(unittest.TestCase):
    def test_equal_both(self):self.assertEqual(check(AUTH,OBS),"PASS_MODEL_ONLY")
    def test_unequal_both(self):
        a,o=copy.deepcopy(AUTH),copy.deepcopy(OBS);a["targets"]["RIGHT"]["value"]="0,06";o["frames"][1]["value"]="0,06"
        self.assertEqual(check(a,o),"PASS_MODEL_ONLY")
    def test_cases(self):
        for mut in [lambda o:o["frames"].pop(),lambda o:o["frames"].append(o["frames"][0]),lambda o:o["frames"][1].update(address="LEFT"),lambda o:o["frames"][1].update(address="NEAR"),lambda o:o["frames"][1].update(datum="B"),lambda o:o["frames"][1].update(value="0,05"),lambda o:o["frames"][1].update(symbol="parallelism"),lambda o:o["frames"][0].update(count=2),lambda o:o["frames"][0].update(branch=["LEFT","RIGHT"]),lambda o:o["frames"][1].update(value="0.04")]:
            o=copy.deepcopy(OBS);mut(o)
            with self.assertRaises(ValueError):check(AUTH,o)
        for a in [{},{"mode":"group","targets":AUTH["targets"]},{"mode":"individual","targets":{"LEFT":AUTH["targets"]["LEFT"]}}]:
            with self.assertRaises(ValueError):check(a,OBS)
if __name__=="__main__":unittest.main()
