"""Приёмка А2 и отказы на подменах двухсторонней механообработки."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from dovetail_guide_geometry import build,read
from dovetail_guide_sheet import audit,draw,design,U


def reject(prefix, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc).startswith(prefix), exc
    else:
        raise AssertionError(f"Ошибка осталась незамеченной: {prefix}")


case = ROOT/"examples/dovetail-guide"
r = json.loads((case/"requirements.json").read_text())
lib = sys.argv[1]
g = read(case/"guide.step", r, lib)
pdf = case/"drawing.pdf"
report = audit(pdf,g,r)
assert report["section_edges"] == 36 and report["lower_bound_side_land_mm"] == 6.325
assert report["controlled_holes"] == 4 and not report["release_allowed"]

with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    candidate = tmp/"rebuilt.pdf"
    draw(candidate,g,r)
    assert candidate.read_bytes() == pdf.read_bytes()
    for mode, code in (("missing_contour","GUIDE_PDF_SECTION"),
                       ("wrong_roughness","GUIDE_PDF_RA"),
                       ("wrong_flatness","GUIDE_PDF_FLATNESS"),
                       ("wrong_depth","GUIDE_PDF_TABLE"),
                       ("wrong_entry","GUIDE_PDF_TABLE")):
        path=tmp/(mode+".pdf")
        draw(path,g,r,mode)
        if mode not in ("wrong_entry","wrong_depth"):
            with fitz.open(pdf) as good,fitz.open(path) as bad:
                assert good[0].get_text()==bad[0].get_text()
        reject(code,audit,path,g,r)
    with fitz.open(pdf) as modified:
        # Перекрыт участок контура внутренней расточки без изменения текста.
        modified[0].draw_rect(fitz.Rect(*(x*U for x in (85,188,91,199))),color=None,fill=(1,1,1))
        masked=tmp/"masked.pdf"
        modified.save(masked)
    reject("GUIDE_PDF_SECTION",audit,masked,g,r)

    import FreeCAD,Part
    req = deepcopy(r)
    req["holes"][1]["kind"]="top_step"
    req["holes"][1]["step_diameter"]=10
    changed=tmp/"wrong-side.step"
    build(Part,FreeCAD.Vector,req).exportStep(str(changed))
    reject("GUIDE_SHAPE",read,changed,r,lib)
    req = deepcopy(r)
    del req["deviation"]["neck"]
    reject("GUIDE_LIMIT",design,g,req)
    req=deepcopy(r)
    req["hole_deviation"]["blind_depth"]="2.50"
    reject("GUIDE_LIMIT",design,g,req)
    req=deepcopy(r)
    req["step_sha256"]=sha256(changed.read_bytes()).hexdigest()
    reject("GUIDE_PAIR",design,g,req)
print("А2: 36 рёбер, 4 отверстия, 6 подмен PDF + 4 ошибки STEP/требований; идентичная пересборка.")
