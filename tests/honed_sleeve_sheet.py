"""Два пояска Ø45, привязки PDF и отдельная синтетическая развёртка."""

from collections import Counter
import json
from math import atan,cos,degrees,radians,sin,tan
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from honed_sleeve_sheet import U,audit,draw
from honed_texture import acute,nominal_band_test,orthographic_angle
from verify_corpus import checked

folder=ROOT/"examples/honed-sleeve"
p=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="honed_sleeve"]
valid=checked(m,ROOT,sys.argv[1],"/usr/bin/python3")
assert valid["verified_training_sheets"]==1 and valid["manufacturing_release_allowed"] is False,valid
g=valid["sheets"][0]["evidence"]["cad"]
assert not g["texture_measured"]

def tokens(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))

def reject(path,prefix):
    try:
        audit(path,g,r)
    except ValueError as exc:
        assert str(exc).startswith(prefix),(path,exc)
    else:
        raise AssertionError(path)

with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for defect,code in (("swap_leads","PDF_FINISH_TARGET"),("groove","PDF_FINISH_TARGET"),
                        ("hide_cross","PDF_CROSSED_SYMBOL"),("swap_axes","PDF_LABEL s"),
                        ("swap_traces","PDF_TRACE_DIRECTION"),("single_trace","PDF_TRACE_DIRECTION"),
                        ("acute_only","PDF_LABEL ±30°")):
        q=work/(defect+".pdf")
        draw(q,g,r,defect)
        if defect!="acute_only":
            assert tokens(q)==tokens(p),defect
        reject(q,code)
    with fitz.open(p) as d:
        page=d[0]
        page.draw_rect(fitz.Rect(*(v*U for v in (80,128,89,136))),color=None,fill=(1,1,1),overlay=True)
        q=work/"hidden-symbol.pdf";d.save(q)
    assert tokens(q)==tokens(p)
    reject(q,"PDF_CROSSED_SYMBOL")
    probe=r"""
from hashlib import sha256
from pathlib import Path
import sys
sys.path[:0]=[sys.argv[1],sys.argv[2]]
from honed_sleeve_geometry import audit,nominal
q=Path(sys.argv[3])
nominal(26).exportStep(str(q))
try:
    audit(q,{"step_sha256":sha256(q.read_bytes()).hexdigest()})
except ValueError as exc:
    assert str(exc)=="STEP_BANDS",exc
else:
    raise AssertionError("Смещённая канавка прошла проверку")
"""
    subprocess.run(["/usr/bin/python3","-c",probe,str(ROOT/"scripts"),sys.argv[1],str(work/"shifted.step")],check=True)

assert acute(30)==acute(60)==60
assert nominal_band_test((-60,60),30,3,.1)=="outside"
assert nominal_band_test((-30,30),60,3,.1)=="outside"
assert nominal_band_test((-32.95,32.95),30,3,.1)=="inconclusive"
assert nominal_band_test((-30,30),30,3,None)=="unverified"
R=22.5
phi=radians(45)
phases=[phi-.0005,phi+.0005]

def image_pair(angle):
    return [(R*sin(t),R*t*tan(radians(angle))) for t in phases]

def raw(pair):
    (x,z),(q,u)=pair
    return degrees(atan((u-z)/(q-x)))

assert abs(raw(image_pair(30))-39.23152)<1e-5
assert abs(raw(image_pair(60))-67.79235)<1e-5
false_angle=degrees(atan(tan(radians(30))*cos(phi)))
assert abs(raw(image_pair(false_angle))-30)<1e-5
assert abs(orthographic_angle(image_pair(false_angle),R,model_confirmed=True)-22.20765)<1e-5
assert orthographic_angle(image_pair(30),R) is None
for angle in (30,60):
    pair=tuple(orthographic_angle(image_pair(z),R,model_confirmed=True) for z in (-angle,angle))
    assert nominal_band_test(pair,angle,3,.1)=="inside_training_interval"
print("СПУРВ.0030: STEP и А3 приняты; восемь PDF и переставленная канавка отклонены; синтетическая оптика проверена.")
