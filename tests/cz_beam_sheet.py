"""Полный учебный лист и контрпример совмещения по одной прямой."""
from collections import Counter
import json
from math import atan,cos,dist,sin
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from cz_beam_geometry import PADS
from cz_beam_sheet import U,audit,draw
from scan_anchor_gate import anchor_altitude,registration_gate
from verify_corpus import checked

lib=sys.argv[1]
folder=ROOT/"examples/cz-beam"
pdf=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="cz_beam"]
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
    for defect,code in (("no_cz","PDF_CZ"),("one_off","PDF_CZ_TARGET"),("land","PDF_CZ_TARGET"),
                        ("wrong_x","PDF_CZ_TARGET")):
        q=p/(defect+".pdf")
        draw(q,g,r,defect)
        if defect!="no_cz":assert tokens(q)==tokens(pdf),defect
        reject(q,code)
    q=p/"mask.pdf"
    with fitz.open(pdf) as d:
        d[0].draw_rect(fitz.Rect(*(v*U for v in (222.0,66.0,226.0,71.8))),fill=(1,1,1),color=None,overlay=True)
        d.save(q)
    assert tokens(q)==tokens(pdf)
    reject(q,"PDF_CZ_VISIBILITY")
    code="""
from pathlib import Path
from hashlib import sha256
import json,sys
sys.path[:0]=sys.argv[1:3]
from cz_beam_geometry import nominal,audit
p=Path(sys.argv[3])
r=json.loads(Path(sys.argv[4]).read_text())
nominal(.16).exportStep(str(p))
r["step_sha256"]=sha256(p.read_bytes()).hexdigest()
try:
    audit(p,r)
except ValueError as e:
    assert str(e)=="STEP_PAD_PLANES"
else:
    raise AssertionError("Площадка не в номинальной плоскости")
"""
    subprocess.run(["/usr/bin/python3","-c",code,str(ROOT/"scripts"),lib,
                    str(p/"wrong.step"),str(folder/"requirements.json")],check=True)

def rotate(point,a):
    x,y,z=point
    return x,y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)

patches=[[(x,y,h) for x in bounds for y in (32,48)] for bounds,h in zip(PADS,(0,.16,0))]
p=[v for patch in patches for v in patch]
angle=-atan(.16/40)
n=rotate((0,0,1),angle)

def width(points,normal):
    v=[sum(x*y for x,y in zip(p,normal)) for p in points]
    return max(v)-min(v)

assert width(p,(0,0,1))==.16
assert abs(width([rotate(v,angle) for v in p],n)-.16)<1e-12
false=patches[0]+[rotate(v,angle) for v in patches[1]]+patches[2]
assert abs(width(false,(0,0,1))-.063999488)<1e-9
anchors=((-70,0,0),(0,0,0),(70,0,0))
assert anchor_altitude(anchors)==0 and all(rotate(v,angle)==v for v in anchors)
w=(70,40,0); moved=rotate(w,angle)
assert abs(dist(w,moved)-.159999)<1e-6
kw=dict(min_altitude_mm=10,max_witness_error_mm=.03)
assert registration_gate(anchors,(w,),(moved,),**kw)=="insufficient_anchor_geometry"
registered=anchors+((0,20,0),)
assert registration_gate(registered,(w,),(moved,),**kw)=="independent_check_failed"
assert registration_gate(registered,(w,),(w,),**kw)=="training_input_gate_passed"
assert registration_gate(registered,(registered[0],),(registered[0],),**kw)=="unverified"
assert registration_gate(registered,(w,),(w,))=="unverified"
print("СПУРВ.0033: А2, STEP, пять PDF и одна STEP подмена; вырожденное совмещение ловится при нулевом остатке.")
