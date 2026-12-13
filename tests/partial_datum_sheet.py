"""Числа, участки и производный элемент — разные проверки."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from axis_datum_zone import guarded_status,straight_axis_zone
from partial_datum_sheet import U,audit,draw
from verify_corpus import checked

lib=sys.argv[1]
folder=ROOT/"examples/partial-datum"
pdf=folder/"drawing.pdf"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="partial_datum"]
valid=checked(m,ROOT,lib,"/usr/bin/python3")
assert valid["verified_training_sheets"]==1 and valid["manufacturing_release_allowed"] is False
g=valid["sheets"][0]["evidence"]["cad"]
assert g["sole_faces"]==1 and g["datum_area_mm2"]==1800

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
    for defect,code in (("right","PDF_DATUM_RANGE"),("whole","PDF_DATUM_RANGE"),
             ("leader","PDF_DATUM_LINK"),("unboxed","PDF_BASIC_DIMENSIONS"),("wall","PDF_AXIS_FCF")):
        q=p/(defect+".pdf")
        draw(q,g,r,defect)
        assert tokens(q)==tokens(pdf),defect
        reject(q,code)
    q=p/"mask.pdf"
    with fitz.open(pdf) as d:
        d[0].draw_rect(fitz.Rect(*(v*U for v in (88,155.8,151,157.8))),fill=(1,1,1),color=None,overlay=True)
        d.save(q)
    assert tokens(q)==tokens(pdf)
    reject(q,"PDF_DATUM_LINK")
    code="""
from pathlib import Path
from hashlib import sha256
import json,sys
sys.path[:0]=sys.argv[1:3]
from partial_datum_geometry import nominal,audit
p=Path(sys.argv[3])
r=json.loads(Path(sys.argv[4]).read_text())
g=nominal(True);b=nominal()
assert g.isValid() and len(g.Solids)==1 and abs(g.Volume-b.Volume)<1e-6
g.exportStep(str(p))
r["step_sha256"]=sha256(p.read_bytes()).hexdigest()
try:
    audit(p,r)
except ValueError as e:
    assert str(e)=="STEP_FORM_OR_ORIENTATION"
else:
    raise AssertionError("Подменён исходный торец")
"""
    subprocess.run(["/usr/bin/python3","-c",code,str(ROOT/"scripts"),lib,
                    str(p/"wrong.step"),str(folder/"requirements.json")],check=True)
p,q=(58,30,0),(57.94,30,40)
true,false=straight_axis_zone(p,q,(0,0,1)),straight_axis_zone(p,q,(-.0015,0,1))
assert abs(true-.060)<1e-8 and false<1e-8
assert abs(straight_axis_zone((67,34,0),(66.94,34,40),(0,0,2))-true)<1e-8
assert guarded_status(true,.05,.004)=="outside"
assert guarded_status(false,.05,.004)=="inside_training_interval"
assert guarded_status(.052,.05,.004)=="inconclusive"
assert guarded_status(.049,.05)=="unverified"
print("СПУРВ.0032: приняты STEP и А2; шесть подмен PDF и одна STEP отклонены; 60/0 мкм подтверждены.")
