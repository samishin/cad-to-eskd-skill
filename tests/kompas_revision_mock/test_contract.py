import copy, unittest
from contract import *

STEP=b"MOCK STEP BYTES NOT CAD"
CSV=b"annotation,address,view,nominal,upper,lower,authority_ref\nD1,root/part/P1,TOP,12,0.02,0,TASK1\nD2,root/part/P2,TOP,12,0,-0.01,TASK1\n"

def fixture():
    w={"frame":"assembly-global-v1","unit":"mm","center":["10","0","0"],"axis":["0","0","1"],"diameter":"12","span":["0","8"]}
    g={"root/part/P1":w,"root/part/P2":dict(w,center=["30","0","0"])}
    a=dict(step_sha=sha(STEP),csv_sha=sha(CSV),geometry_sha=digest(g),authority_ref="TASK1",approved=True)
    p=plan(STEP,CSV,g,a)
    s=dict(session_id="S1",model_sha=sha(b"mock m3d"),document_sha=sha(b"mock cdw"),source_step_sha=p["step_sha"],geometry_sha=p["geometry_sha"],rebuilt=True,unsaved=False,native_proven=False)
    obs={k:s[k] for k in ("session_id","model_sha","document_sha")}
    obs["rows"]=[dict(q,geometry_witness=witness(g[q["address"]]),candidate_count=1,visible=True,associative=True,auto_nominal=True,native_id="N"+k,native_base_id="P"+k) for k,q in p["rows"].items()]
    for o in obs["rows"]: del o["authority_ref"]
    return [p,STEP,CSV,g,a,s,obs,copy.deepcopy(obs)]

class Test(unittest.TestCase):
    def test_exact(self): self.assertEqual(verify(*fixture())["status"],"MOCK_READY")
    def test_reorder(self):
        x=fixture();x[-1]["rows"].reverse(); self.assertEqual(verify(*x)["annotation_count"],2)
    def test_native_ids_changed(self):
        x=fixture()
        for o in x[-1]["rows"]:o["native_id"]+="R";o["native_base_id"]+="R"
        self.assertFalse(verify(*x)["native_proven"])
    def test_rejects(self):
        mutations=[
            ("different STEP",lambda x:x.__setitem__(1,b"changed")),
            ("different CSV",lambda x:x.__setitem__(2,CSV.replace(b"0.02",b"0.03"))),
            ("authority absent",lambda x:x[4].__setitem__("approved",False)),
            ("authority mismatch",lambda x:x[4].__setitem__("authority_ref","TASK2")),
            ("fake geometry revision",lambda x:x[4].__setitem__("geometry_sha","0"*64)),
            ("same diameter swapped",lambda x:x[6]["rows"][0].__setitem__("geometry_witness",x[6]["rows"][1]["geometry_witness"])),
            ("wrong feature",lambda x:x[6]["rows"][0].__setitem__("address","root/part/P2")),
            ("wrong view",lambda x:x[6]["rows"][0].__setitem__("view","FRONT")),
            ("ambiguous",lambda x:x[6]["rows"][0].__setitem__("candidate_count",2)),
            ("hidden",lambda x:x[6]["rows"][0].__setitem__("visible",False)),
            ("manual nominal",lambda x:x[6]["rows"][0].__setitem__("auto_nominal",False)),
            ("nonassociative",lambda x:x[6]["rows"][0].__setitem__("associative",False)),
            ("wrong nominal",lambda x:x[6]["rows"][0].__setitem__("nominal","13")),
            ("wrong upper",lambda x:x[6]["rows"][0].__setitem__("upper","0")),
            ("wrong lower",lambda x:x[6]["rows"][0].__setitem__("lower","-0.01")),
            ("duplicate native",lambda x:x[6]["rows"][1].__setitem__("native_id",x[6]["rows"][0]["native_id"])),
            ("wrong import source",lambda x:x[5].__setitem__("source_step_sha","0"*64)),
            ("wrong import geometry",lambda x:x[5].__setitem__("geometry_sha","0"*64)),
            ("duplicate native base",lambda x:x[6]["rows"][1].__setitem__("native_base_id",x[6]["rows"][0]["native_base_id"])),
            ("missing",lambda x:x[6]["rows"].pop()),
            ("duplicate annotation",lambda x:x[6]["rows"].append(x[6]["rows"][0])),
            ("session stale",lambda x:x[6].__setitem__("session_id","S2")),
            ("CDW stale",lambda x:x[7].__setitem__("document_sha","0"*64)),
            ("model stale",lambda x:x[7].__setitem__("model_sha","0"*64)),
            ("unsaved",lambda x:x[5].__setitem__("unsaved",True)),
            ("not rebuilt",lambda x:x[5].__setitem__("rebuilt",False)),
            ("native claimed",lambda x:x[5].__setitem__("native_proven",True)),
            ("reopen loses association",lambda x:x[7]["rows"][0].__setitem__("associative",False)),
            ("unknown field",lambda x:x[7]["rows"][0].__setitem__("fake",True)),
            ("wrong units",lambda x:x[3]["root/part/P1"].__setitem__("unit","inch")),
            ("wrong frame",lambda x:x[3]["root/part/P1"].__setitem__("frame","view")),
        ]
        for label, fn in mutations:
            with self.subTest(label=label):
                x=fixture();fn(x)
                with self.assertRaises(Reject):verify(*x)
    def test_reapproved_change_requires_new_plan(self):
        x=fixture(); x[1]=b"REVISED MOCK STEP"
        x[4]["step_sha"]=sha(x[1])
        with self.assertRaisesRegex(Reject,"plan stale"):verify(*x)
    def test_bad_csv(self):
        cases=[CSV.replace(b"0.02,0",b"-0.02,0"),CSV.replace(b"D2,",b"D1,"),CSV.replace(b"root/part/P2",b"root/part/P1"),CSV.replace(b"nominal",b"dimension")]
        for raw in cases:
            with self.subTest(raw=raw):
                with self.assertRaises(Reject):read_csv(raw)
if __name__=="__main__":unittest.main(verbosity=2)
