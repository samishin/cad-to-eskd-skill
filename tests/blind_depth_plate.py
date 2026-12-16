"""Подмена стороны глубины при сохранении проекций и набора напечатанных чисел."""
from collections import Counter
from hashlib import sha256
import json
from math import isclose,pi
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from blind_depth_plate_geometry import audit as cad_audit,build,read,DEPTHS

FIX=ROOT/"examples/blind-depth-plate"
REQ=json.loads((FIX/"requirements.json").read_text())

def reject(code,func,*args):
    try:
        func(*args)
    except ValueError as exc:
        assert str(exc)==code,exc
    else:
        raise AssertionError(code)

def cad(work):
    import FreeCAD,Part,TechDraw
    v=FreeCAD.Vector
    source=FIX/"plate.step"
    other=work/"swapped.step"
    build(tuple(18-d for d in DEPTHS)).exportStep(str(other))
    result=cad_audit(source,REQ)
    a,b=read(source),read(other)
    assert isclose(a.Volume,b.Volume,abs_tol=1e-8)
    assert (a.Solids[0].CenterOfMass-b.Solids[0].CenterOfMass).Length<1e-8
    assert isclose(a.cut(b).Volume+b.cut(a).Volume,384*pi,abs_tol=1e-7)

    # Сравниваем координаты отрезков и выборки кривых отдельно в каждом
    # классе видимости HLR. Кратность совпадающих следов не нужна на листе.
    def projections(shape,direction):
        def signature(e):
            lo,hi=e.FirstParameter,e.LastParameter
            pts=tuple(tuple(round(t,6) for t in e.valueAt(lo+(hi-lo)*i/16))
                      for i in range(17))
            return min(pts,pts[::-1])
        return [set(signature(e) for e in f.Edges) if f else set()
                for f in TechDraw.projectEx(shape,direction)]
    for direction in (v(0,0,1),v(0,-1,0),v(1,0,0)):
        p,q=projections(a,direction),projections(b,direction)
        assert any(p) and p==q,(direction,[i for i in range(len(p)) if p[i]!=q[i]])

    def section(shape):
        face=Part.Face(Part.makePolygon([v(-1,15,-1),v(91,15,-1),v(91,15,21),v(-1,15,21),v(-1,15,-1)]))
        return sorted((round(e.CenterOfMass.x,6),round(e.CenterOfMass.z,6)) for e in shape.section(face).Edges
                      if isclose(e.Length,8,abs_tol=1e-8) and e.BoundBox.ZLength<1e-8)
    assert section(a)==[(20,14),(60,8)] and section(b)==[(20,8),(60,14)]
    reject("DEPTH_STEP_REVISION",cad_audit,other,REQ)
    reject("DEPTH_STEP_ADDRESS",cad_audit,other,REQ|{"step_sha256":sha256(other.read_bytes()).hexdigest()})
    bad_req=REQ|{"holes":[h|{"depth_mm":18-h["depth_mm"]} for h in REQ["holes"]]}
    reject("DEPTH_APPROVED_REQUIREMENTS",cad_audit,other,bad_req)
    (work/"from_cad.json").write_text(json.dumps(result))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--cad":
        sys.path.insert(0,sys.argv[2])
        cad(Path(sys.argv[3]))
        sys.exit(0)
    from blind_depth_plate_sheet import audit,draw
    with TemporaryDirectory() as work:
        tmp=Path(work)
        lib=sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib"
        python=sys.argv[2] if len(sys.argv)>2 else "/usr/bin/python3"
        subprocess.run([python,__file__,"--cad",lib,work],check=True,timeout=45)
        g=json.loads((tmp/"from_cad.json").read_text())
        good=FIX/"drawing.pdf"
        assert audit(good,g,REQ)["checked_rows"]==["1","2","3","4"]
        def tokens(p): return Counter(subprocess.check_output(["pdftotext",str(p),"-"],text=True).split())
        for part,code in (("table","DEPTH_PDF_ROW_1"),("section","DEPTH_PDF_SECTION")):
            trial=tmp/(part+".pdf")
            draw(trial,g,REQ,part)
            assert tokens(good)==tokens(trial)
            reject(code,audit,trial,g,REQ)
    print("PASS: совпали проекции HLR, объём, центр масс и слова; проверка различила дно, адрес и подмену PDF.")
