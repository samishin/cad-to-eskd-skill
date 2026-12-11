"""Искажения итогового А2 и номинальной привязки STEP."""
import json
from math import cos,radians,sin
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from polar_flange_sheet import audit,draw

base=root/"examples"/"polar-flange"
req=json.loads((base/"requirements.json").read_text())
g=json.loads(check_output(["/usr/bin/python3",str(root/"scripts/polar_flange_geometry.py"),
                           str(base/"flange.step"),"--freecad-lib",sys.argv[1]]))
ref=base/"drawing.pdf"
report=audit(ref,g,req)
assert report["phase_deg"]==[12,-18] and report["toleranced_fields"]==11
assert report["section_edges"]==12 and not report["release_allowed"]


def rejects(code, p, geometry=g, r=req):
    try:
        audit(p,geometry,r)
    except ValueError as exc:
        assert str(exc).startswith(code),exc
    else:
        raise AssertionError(code)


with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    rebuilt=work/"rebuilt.pdf"
    draw(rebuilt,g,req)
    assert rebuilt.read_bytes()==ref.read_bytes()
    for fault,code in (("wrong_group","POLAR_PDF_LEADER"),("wrong_cut","POLAR_PDF_CUT"),
                       ("omit_tolerance","POLAR_PDF_TABLE"),("wrong_ra","POLAR_PDF_RA")):
        bad=work/(fault+".pdf")
        draw(bad,g,req,**{fault:True})
        rejects(code,bad)
    bad=work/"masked.pdf"
    with fitz.open(ref) as doc:
        page=doc[0]
        w=next(w for w in page.get_text("words") if w[4]=="±15′")
        page.draw_rect(fitz.Rect(*w[:4])+(-.3,-.3,.3,.3),color=None,fill=(1,1,1))
        doc.save(bad)
    with fitz.open(bad) as shifted,fitz.open(ref) as before:
        assert shifted[0].get_text()==before[0].get_text()
    rejects("POLAR_PDF_TABLE",bad)
angle=radians(2)
shift=[(x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle)) for x,y in g["outer"]]
rejects("PHASE_LOCATION",ref,g|{"outer":shift})
rejects("POLAR_PAIR",ref,g,req|{"step_sha256":"0"*64})
print("PASS: итоговый А2 воспроизведён, семь ошибок отвергнуты.")
