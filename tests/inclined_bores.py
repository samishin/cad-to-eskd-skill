"""Проверка подмен STEP и потери адреса на учебном чертеже наклонных отверстий."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from inclined_bores_sheet import audit,draw

P=ROOT/"examples/inclined-bores"
GEOM=ROOT/"scripts/inclined_bores_geometry.py"
REQ=json.loads((P/"requirements.json").read_text())
LIB="/usr/lib/freecad/lib"


def rejected(fn,key):
    try:
        fn()
    except ValueError as exc:
        assert key in str(exc),exc
    else:
        raise AssertionError(key)


def cad(step,req):
    p=subprocess.run(["/usr/bin/python3",str(GEOM),str(step),str(req),
                      "--freecad-lib",LIB],capture_output=True,text=True)
    if p.returncode:raise ValueError(p.stderr)
    return json.loads(p.stdout)


def make_mutations(tmp):
    code="""
import sys
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
from math import cos,pi
from pathlib import Path
V=FreeCAD.Vector
d=Path(sys.argv[2])
for name in ("reversed","ellipse"):
    s=Part.makeBox(80,60,12)
    for x,y,sign in ((20,15,1),(60,45,-1)):
        if name=="reversed":
            n=V(-sign*.5,0,-cos(pi/6))
            tool=Part.makeCylinder(5,32,V(x,y,12)-8*n,n)
        else:
            tool=Part.Face(Part.Wire([Part.Ellipse(V(x,y,-3),5/cos(pi/6),5).toShape()])).extrude(V(0,0,18))
        s=s.cut(tool)
    p=d/(name+".step")
    s.exportStep(str(p))
    opened=Part.read(str(p))
    assert opened.isValid() and len(opened.Solids)==1
"""
    subprocess.run(["/usr/bin/python3","-c",code,LIB,str(tmp)],check=True)
    for name,key in [("reversed","INCLINED_ADDRESS"),("ellipse","INCLINED_CYLINDERS")]:
        p=tmp/(name+".step")
        f=tmp/(name+".json")
        f.write_text(json.dumps(REQ|{"step_sha256":sha256(p.read_bytes()).hexdigest()}))
        rejected(lambda:cad(p,f),key)


def main():
    g=cad(P/"plate.step",P/"requirements.json")
    assert len(g["bores"])==2 and all(len(b["rings"])==7 for b in g["bores"])
    assert audit(P/"drawing.pdf",g,REQ)["manufacturing_release_allowed"] is False
    rejected(lambda:audit(P/"drawing.pdf",g,REQ|{"manufacturing_release_allowed":True}),
             "INCLINED_REQUIREMENTS")
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        for mode,key in [("swap_table","INCLINED_PDF_TABLE"),("swap_sections","INCLINED_PDF_SECTION"),
                         ("missing_rough","INCLINED_PDF_ROUGH")]:
            p=tmp/(mode+".pdf")
            draw(p,g,REQ,mode)
            rejected(lambda:audit(p,g,REQ),key)
        make_mutations(tmp)
    print("PASS: эталон; два подменённых STEP, три испорченных PDF и ложный допуск к выпуску отклонены.")


if __name__=="__main__":
    main()
