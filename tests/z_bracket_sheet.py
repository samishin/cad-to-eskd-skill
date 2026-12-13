"""Приёмка одного А3 и дифференциальные пробы STEP/DXF/PDF."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import ezdxf
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from verify_corpus import checked
from z_bracket_flat import audit as flat,draw as flat_draw,expected
from z_bracket_sheet import U,audit,draw

lib=sys.argv[1]
folder=ROOT/"examples/z-bracket"
r=json.loads((folder/"requirements.json").read_text())
m=json.loads((ROOT/"examples/corpus-v1.json").read_text())
m["sheets"]=[e for e in m["sheets"] if e["profile"]=="z_bracket"]
valid=checked(m,ROOT,lib,"/usr/bin/python3")
assert valid["verified_training_sheets"]==1 and valid["manufacturing_release_allowed"] is False
g=valid["sheets"][0]["evidence"]["cad"]

def reject(code,func,*args):
    try:
        func(*args)
    except ValueError as exc:
        assert str(exc).startswith(code),(code,exc)
    else:
        raise AssertionError(code)

def tokens(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))

k=r["k_factors"]
old=[.6,.3]
l,h,b=expected(k)
l2,h2,b2=expected(old)
assert abs(l-l2)<1e-12 and h[0]==h2[0] and abs(h[2][0]-h2[2][0])<1e-12
assert abs(h2[1][0]-h[1][0]-.9424778)<1e-7
assert all(abs(z-y-.4712389)<1e-7 for y,z in zip(b,b2))

with TemporaryDirectory() as work:
    p=Path(work)
    to=p/"flat.dxf"
    flat_draw(to,old)
    nominal=ezdxf.readfile(folder/"layout.dxf").modelspace()
    changed=ezdxf.readfile(to).modelspace()
    assert list(nominal.query("LWPOLYLINE")[0].get_points("xy"))==list(changed.query("LWPOLYLINE")[0].get_points("xy"))
    assert flat(to,old)["machine_ready"] is False
    reject("DXF_HOLE_POSITION",flat,to,k)
    for defect,code in (("middle","DXF_HOLE_POSITION"),("fold","DXF_BEND_POSITION"),("layer","DXF_LAYER_ROLES")):
        flat_draw(to,k,defect)
        reject(code,flat,to,k)
    doc=ezdxf.readfile(folder/"layout.dxf");doc.units=1;doc.saveas(to)
    reject("DXF_UNITS",flat,to,k)
    pdf=folder/"drawing.pdf"
    for defect,code in (("sign","PDF_FORMED_PROFILE"),("middle","PDF_HOLE_GEOMETRY")):
        q=p/(defect+".pdf")
        draw(q,g,r,defect)
        assert tokens(q)==tokens(pdf)
        reject(code,audit,q,g,r)
    q=p/"mask.pdf"
    with fitz.open(pdf) as d:
        d[0].draw_rect(fitz.Rect(*(v*U for v in (260,90,401,98))),fill=(1,1,1),color=None,overlay=True)
        d.save(q)
    assert tokens(q)==tokens(pdf)
    reject("PDF_REQUIREMENTS",audit,q,g,r)
    probe="""
from pathlib import Path
from hashlib import sha256
import json,sys
sys.path[:0]=sys.argv[1:3]
from z_bracket_geometry import audit,nominal
from z_bracket_model import geometry
p=Path(sys.argv[3])
r=json.loads(Path(sys.argv[4]).read_text())
g=nominal(90)
base=nominal()
assert g.isValid() and len(g.Solids)==1
assert abs(g.Volume-base.Volume)<1e-6
assert all(abs(x-y)<1e-6 for x,y in zip(geometry(90)[-1][1],(28.697441,43.779800)))
g.exportStep(str(p))
r["step_sha256"]=sha256(p.read_bytes()).hexdigest()
try:
    audit(p,r)
except ValueError as e:
    assert str(e)=="STEP_FOLDS_OR_HOLES"
else:
    raise AssertionError("GEOMETRY_SIGN")
"""
    subprocess.run(["/usr/bin/python3","-c",probe,str(ROOT/"scripts"),lib,
                    str(p/"inverted.step"),str(folder/"requirements.json")],check=True)
print("СПУРВ.0031: А3, STEP и отдельный DXF проверены; 5 DXF, 3 PDF и 1 STEP подмены отклонены.")
