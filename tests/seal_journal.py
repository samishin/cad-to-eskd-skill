"""Мутации зоны PDF и карты макроследа, STEP переоткрывается до выпуска листа."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from seal_journal_geometry import OUTER,audit as cad,solid
from seal_journal_measure import evaluate
from seal_journal_sheet import draw,audit


def reject(fn,code):
    try:fn()
    except ValueError as exc:assert str(exc)==code,exc
    else:raise AssertionError(code)


def run(lib):
    sys.path.insert(0,lib)
    root=ROOT/"examples/seal-journal"
    req=json.loads((root/"requirements.json").read_text())
    g=cad(root/"shaft.step",req)
    audit(root/"drawing.pdf",g,req)
    data=json.loads((root/"protocol.json").read_text())
    results=[]
    for case in data["cases"]:
        r=evaluate(case["observation"])
        assert r["status"]==case["expected"] and not r["release_allowed"]
        results.append(r)
    assert [r["lead_mm"] for r in results[:3]]==[0,.132,-.132]
    assert .06018<results[1]["angle_deg"]<.06019 and results[2]["angle_deg"]==-results[1]["angle_deg"]
    assert abs(min(r["ra_range_um"][0] for r in results[:3])-.25464)<.00003
    assert max(r["ra_range_um"][1] for r in results[:3])-min(r["ra_range_um"][0] for r in results[:3])<.00003
    obs=data["cases"][1]["observation"]
    for patch in ({"angular_traces":[0,360]},{"surface":"neck_x34_x57"},
                  {"revision":"02"},{"common_axial_reference":False},{"state":"before_finishing"}):
        assert evaluate(obs|patch)["status"]=="not_established"
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for option,code in (("wrong_zone","PDF_ZONE"),("angle","PDF_TT"),("drop_control","PDF_TT")):
            p=tmp/(option+".pdf")
            draw(p,g,req,option)
            reject(lambda:audit(p,g,req),code)
        q=tmp/"wrong.step"
        outline=[(x,(z+.1 if x==1 or (x,z)==(30,20) else z)) for x,z in OUTER]
        solid(outline).exportStep(str(q))
        reject(lambda:cad(q,req|{"step_sha256":sha256(q.read_bytes()).hexdigest()}),"STEP_FORM")
    print("PASS: номинальный STEP, три подмены PDF, три карты и пять нарушений протокола.")


if __name__=="__main__":
    run(sys.argv[1])
