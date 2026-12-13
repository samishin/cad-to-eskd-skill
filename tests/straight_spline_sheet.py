"""Приёмка А2, перепутанный сбег и нормативная привязка шлицев."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from straight_spline_geometry import build,departure,read
from straight_spline_sheet import audit,draw,design,U


def reject(prefix,fn,*args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc).startswith(prefix),exc
    else:
        raise AssertionError(prefix)


lib=sys.argv[1]
case=ROOT/"examples/straight-spline"
r=json.loads((case/"requirements.json").read_text())
g=read(case/"shaft.step",lib)
p=case/"drawing.pdf"
report=audit(p,g,r)
assert report["teeth"]==8 and report["full_mm"]==150 and report["runout_mm"]==8
assert report["centering"]=="d" and report["projected_edges"]>=32 and not report["release_allowed"]

with tempfile.TemporaryDirectory() as d:
    folder=Path(d)
    f=folder/"rebuilt.pdf"
    draw(f,g,r)
    assert f.read_bytes()==p.read_bytes()
    for mode,code in (("wrong_boundary","SPLINE_PDF_BOUNDARY"),("thick_boundary","SPLINE_PDF_BOUNDARY"),
                      ("no_boundary","SPLINE_PDF_BOUNDARY"),("wrong_anchor","SPLINE_PDF_ANCHOR"),
                      ("wrong_centering","SPLINE_PDF_FIT"),("wrong_fields","SPLINE_PDF_FIT"),
                      ("lost_profile","SPLINE_PDF_SECTION")):
        q=folder/(mode+".pdf")
        draw(q,g,r,mode)
        if mode not in ("wrong_fields","wrong_centering"):
            with fitz.open(p) as good,fitz.open(q) as bad:
                assert good[0].get_text()==bad[0].get_text()
        reject(code,audit,q,g,r)
    with fitz.open(p) as doc:
        page=doc[0];before=page.get_text()
        page.draw_rect(fitz.Rect(*(v*U for v in (313,179,446,186))),color=None,fill=(1,1,1))
        assert before==page.get_text()
        q=folder/"masked.pdf";doc.save(q)
    reject("SPLINE_PDF_FIT",audit,q,g,r)

    import FreeCAD,Part
    mutated=folder/"short.step"
    build(Part,FreeCAD.Vector,full_end=161).exportStep(str(mutated))
    body=Part.read(str(mutated))
    assert body.isValid() and len(body.Solids)==1 and abs(body.BoundBox.ZLength-212)<1e-6
    reject("SPLINE_RUNOUT",read,mutated,lib)
    reject("SPLINE_PAIR",design,g,r|{"step_sha256":sha256(mutated.read_bytes()).hexdigest()})
    reject("SPLINE_FIT",design,g,r|{"centering":"D"})
    os=r["deviations"].copy();del os["150"]
    reject("SPLINE_LIMIT",design,g,r|{"deviations":os})
assert departure(.04)<.05<departure(.06)
assert departure(.06,45)<.03
print("А2: 8 шлицев, 150 мм полного профиля и сбег 8 мм; 8 подмен PDF и 4 отказа STEP/требований.")
