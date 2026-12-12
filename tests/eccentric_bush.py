"""Два реальных STEP с номинальной стенкой и прорывом в пределе; мутации PDF."""
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from eccentric_bush_sheet import audit,draw,limit_data

base=root/"examples"/"eccentric-bush"
r=json.loads((base/"requirements.json").read_text())
ref=base/"drawing.pdf"


def geometry(step,*extra):
    return json.loads(check_output(["/usr/bin/python3",str(root/"scripts/eccentric_bush_geometry.py"),
                                    str(step),"--freecad-lib",sys.argv[1],*extra]))


def reject(code, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc).startswith(code),exc
    else:
        raise AssertionError(code)


g=geometry(base/"bush.step")
found=audit(ref,g,r)
assert found["minimum_wall_nominal_mm"]==.5 and found["minimum_wall_limit_mm"]==.3
assert found["dimensions_checked"]==8 and not found["release_allowed"]
with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    rebuilt=work/"rebuilt.pdf"
    draw(rebuilt,g,r)
    assert rebuilt.read_bytes()==ref.read_bytes()
    for e in ("7.8","7.85"):
        model=geometry(work/(e+".step"),"--create-training",e)
        assert model["size"][0]/2-model["size"][5]/2-model["size"][7]>0
        reject("ECC_BREAKOUT",limit_data,model,r|{"step_sha256":model["step_sha256"]})
    for fault,code in (("wrong_section","ECC_SECTION"),("wrong_ra","ECC_RA")):
        bad=work/(fault+".pdf")
        draw(bad,g,r,**{fault:True})
        reject(code,audit,bad,g,r)
    bad=work/"hidden-offset.pdf"
    with fitz.open(ref) as doc:
        page=doc[0]
        w,=[w for w in page.get_text("words") if w[4]=="7,5"]
        page.draw_rect(fitz.Rect(*w[:4])+(-.3,-.3,.3,.3),color=None,fill=(1,1,1))
        doc.save(bad)
    with fitz.open(ref) as a,fitz.open(bad) as b:
        assert a[0].get_text()==b[0].get_text()
    reject("ECC_DIM",audit,bad,g,r)
    reject("ECC_PAIR",audit,ref,g,r|{"step_sha256":"0"*64})
print("PASS: А3 идентичен, две геометрии в пределе и четыре другие ошибки отклонены.")
