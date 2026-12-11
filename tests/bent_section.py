"""Два непараллельных среза STEP и три подмены PDF с теми же словами."""
from collections import Counter
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from bent_section_audit import audit
from bent_section_sheet import draw


def words(path):
    with fitz.open(path) as d:
        return Counter(w[4] for w in d[0].get_text("words"))


with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    step=work/"flange.step"
    g=json.loads(check_output(["/usr/bin/python3",str(root/"scripts/bent_section_geometry.py"),
                               str(step),"--freecad-lib",sys.argv[1],"--create-training"]))
    assert g["gaps_mm3"]==[0,0]
    assert g["axes"]==[[-30,0],[40,30]]
    assert g["branches"]==[[-1,0],[.8,.6]]
    floor=[abs(p[0]-q[0]) for p,q in g["cuts"][1] if p[1]==q[1]==9]
    offaxis=[abs(p[0]-q[0]) for p,q in g["offaxis_right"] if p[1]==q[1]==9]
    assert floor==[12] and len(offaxis)==1 and round(offaxis[0],3)==10.392
    p=work/"drawing.pdf"
    draw(p,g)
    assert audit(p,g)=={"branches":2,"section_edges":16,"release_allowed":False}
    for fault,code in (("project_x","PDF_BENT_SECTION"),("straight_trace","PDF_BENT_TRACE"),
                       ("false_seam","PDF_BENT_SECTION")):
        bad=work/f"{fault}.pdf"
        draw(bad,g,**{fault:True})
        assert words(bad)==words(p)
        try:audit(bad,g)
        except ValueError as exc:assert str(exc).startswith(code),exc
        else:raise AssertionError(fault)
    req=json.loads((root/"examples/bent-section/requirements.json").read_text())
    # Новая тестовая копия STEP имеет другой хеш при тех же номиналах.
    req["step_sha256"]=g["step_sha256"]
    p=work/"training.pdf"
    draw(p,g,req)
    assert audit(p,g,req)["working_size_fields"]==10
    def rejects(path,requirements,code):
        try:
            audit(path,g,requirements)
        except ValueError as exc:
            assert str(exc).startswith(code),exc
        else:
            raise AssertionError(code)

    bad=work/"bad-depth.pdf"
    changed=req|{"hole_devs":[*req["hole_devs"][:5],"±0,25",*req["hole_devs"][6:]]}
    draw(bad,g,changed)
    rejects(bad,req,"PDF_BENT_TABLE")
    bad=work/"wrong-roughness.pdf"
    draw(bad,g,req|{"bottom_ra":"6,3"})
    rejects(bad,req,"PDF_BENT_ROUGHNESS")
    rejects(p,req|{"step_sha256":"0"*64},"PDF_BENT_REVISION")
    bad=work/"hidden-deviation.pdf"
    from bent_section_audit import U
    with fitz.open(p) as doc:
        page=doc[0]
        word,=[w for w in page.get_text("words") if w[4]=="±0,15" and 464 <w[0]/U<507]
        box=fitz.Rect(*word[:4])+(-.3,-.3,.3,.3)
        page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
        doc.save(bad)
    assert words(bad)==words(p)
    rejects(bad,req,"PDF_BENT_TABLE")
print("PASS: два среза FreeCAD, 16 рёбер А–А, 7 отказов по геометрии, требованиям и PDF.")
