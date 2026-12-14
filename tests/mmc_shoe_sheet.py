"""Приёмка А3 и отдельный контроль действующей границы."""
from collections import Counter
import json
from math import cos,hypot,pi,sin
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mmc_ellipse_boundary import evaluate
from mmc_shoe_sheet import U,audit,draw
from verify_corpus import checked

lib=sys.argv[1]
folder=ROOT/"examples/mmc-shoe"
pdf=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="mmc_shoe"]
valid=checked(m,ROOT,lib,"/usr/bin/python3")
assert valid["verified_training_sheets"]==1 and valid["manufacturing_release_allowed"] is False
g=valid["sheets"][0]["evidence"]["cad"]

def tokens(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))

def reject(path,code):
    try:
        audit(path,g,r)
    except ValueError as e:
        assert str(e)==code,(code,e)
    else:
        raise AssertionError(code)

with tempfile.TemporaryDirectory() as work:
    p=Path(work)
    for defect,code in (("none","PDF_MMC_FEATURE_CELL"),("lmc","PDF_MMC_FEATURE_CELL"),
                        ("on_datum","PDF_MMC_FEATURE_CELL"),("unbox","PDF_MMC_BASIC_32"),
                        ("reorder","PDF_MMC_DATUM_ORDER"),("wall","PDF_MMC_TARGET")):
        q=p/(defect+".pdf")
        draw(q,g,r,defect)
        if defect in ("unbox","reorder","wall"):assert tokens(q)==tokens(pdf),defect
        reject(q,code)
    q=p/"mask.pdf"
    with fitz.open(pdf) as d:
        d[0].draw_rect(fitz.Rect(*(v*U for v in (176.8,55.7,181.5,60.3))),fill=(1,1,1),color=None,overlay=True)
        d.save(q)
    assert tokens(q)==tokens(pdf)
    reject(q,"PDF_MMC_FEATURE_CELL")
    code="""
from pathlib import Path
from hashlib import sha256
import json,sys
sys.path[:0]=sys.argv[1:3]
from mmc_shoe_geometry import nominal,audit
p=Path(sys.argv[3])
r=json.loads(Path(sys.argv[4]).read_text())
g=nominal(True);b=nominal()
assert g.isValid() and len(g.Solids)==1 and abs(g.Volume-b.Volume)<1e-6
g.exportStep(str(p))
r["step_sha256"]=sha256(p.read_bytes()).hexdigest()
try:
    audit(p,r)
except ValueError as e:
    assert str(e)=="STEP_FORM_OR_TARGET"
else:
    raise AssertionError("Диаметры поменялись местами")
"""
    subprocess.run(["/usr/bin/python3","-c",code,str(ROOT/"scripts"),lib,
                    str(p/"wrong.step"),str(folder/"requirements.json")],check=True)

for a,b,q,want,rad in ((5.01,5.03,1.001997003996,"synthetic_interference",4.970),
                      (5.03,5.01,.994044678253,"synthetic_clearance",4.990)):
    result=evaluate(a,b,.04,(10,10.06),.05,radial_uncertainty=.001)
    assert result["boundary_diameter_mm"]==9.95
    assert result["nominal_center_sizes_ok"] and result["diameter_interval_mm"]==(10.02,10.06)
    assert abs(result["max_ellipse_q"]-q)<1e-12 and result["state"]==want
    assert abs(min(hypot(.04+a*cos(j*pi/10000),b*sin(j*pi/10000)) for j in range(20000))-rad)<1e-8
    assert evaluate(a,b,.04,(10,10.06),.05)["state"]=="unverified"
assert evaluate(5.01,5.03,.04,(10,10.06),.05,radial_uncertainty=.006)["state"]=="inconclusive"
assert evaluate(5.03,5.01,.04,(10,10.06),.05,radial_uncertainty=.016)["state"]=="inconclusive"
print("СПУРВ.0034: STEP, А3, 7 PDF-подмен и 1 STEP-подмена; одинаковые размеры, но разные решения по границе Ⓜ.")
