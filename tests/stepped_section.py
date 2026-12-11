"""Приёмка А2 и подмены с тем же набором слов."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from stepped_section_sheet import audit,draw
from verify_corpus import checked
from profile_preflight import route

src=root/"examples/stepped-section"
orig=src/"drawing.pdf"
step=src/"plate.step"
req=json.loads((src/"requirements.json").read_text())
lib=sys.argv[1]
g=json.loads(check_output(["/usr/bin/python3",str(root/"scripts/stepped_section_geometry.py"),str(step),"--freecad-lib",lib]))
assert g["gaps_mm3"]==[0,0]
features=["solid","rectangular_outline","offset_counterbores","stepped_cut","through_hole","blind_flat_hole"]
assert route("plate",features)["route"]=="reference"
assert route("plate",features+["angled_hole"])["unhandled_features"]==["angled_hole"]
report=audit(orig,g,req)
assert report["endings"]==["through","blind"]
assert report["matched_table_headers"]==7
assert report["linear_ligament_minima_mm"][1]["y_far"]==7.6
assert report["linear_ligament_minima_mm"][1]["under_blind_floor"]==11.75
assert "under_blind_floor" not in report["linear_ligament_minima_mm"][0]
manifest=json.loads((root/"examples/corpus-v1.json").read_text())
single={**manifest,"sheets":[r for r in manifest["sheets"] if r["id"]=="СПУРВ.0019"]}
assert checked(single,root,lib,"/usr/bin/python3")["verified_training_sheets"]==1

def words(pdf):
    with fitz.open(pdf) as doc:return Counter(w[4] for w in doc[0].get_text("words"))

with tempfile.TemporaryDirectory() as work:
    for key,error in (("wrong_step","PDF_STEPPED_TRACE"),
                      ("wrong_bore","PDF_STEPPED_SECTION"),("wrong_table","PDF_STEPPED_TABLE"),
                      ("swap_axes","PDF_STEPPED_TABLE: заголовок столбца 2"),
                      ("drift_plan","PDF_STEPPED_VIEW: отверстие 2, bore")):
        p=Path(work)/(key+".pdf")
        draw(p,g,req,**{key:True})
        assert words(p)==words(orig)
        try:audit(p,g,req)
        except ValueError as exc:assert str(exc).startswith(error),exc
        else:raise AssertionError(key)
    for name,target,location in (
        ("termination","сквозное","строка 1"),
        ("header-x","X","заголовок столбца 2"),
        ("header-y","Y","заголовок столбца 3"),
        ("depth-reference","верхней","отсчёт глубин"),
    ):
        hidden=Path(work)/f"hidden-{name}.pdf"
        with fitz.open(orig) as doc:
            page=doc[0]
            box,=(fitz.Rect(w[:4]) for w in page.get_text("words")
                  if w[4]==target and (w[1]+w[3])/2*25.4/72<134)
            page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
            doc.save(hidden)
        assert words(hidden)==words(orig)
        try:audit(hidden,g,req)
        except ValueError as exc:assert str(exc)==f"PDF_STEPPED_TABLE: {location}: значение скрыто.",exc
        else:raise AssertionError(name)
    masked=Path(work)/"masked-outer-circle.pdf"
    with fitz.open(orig) as doc:
        page=doc[0]
        before=len(page.get_drawings())
        page.draw_rect(fitz.Rect(*(v*72/25.4 for v in (222,188,226,192))),
                       fill=(1,1,1),color=None,overlay=True)
        doc.save(masked)
    with fitz.open(masked) as doc:
        assert len(doc[0].get_drawings())==before+1
    assert words(masked)==words(orig)
    try:audit(masked,g,req)
    except ValueError as exc:
        assert str(exc)=="PDF_STEPPED_VIEW: отверстие 2, counter: скрыта часть окружности.",exc
    else:raise AssertionError("Вектор под белой маской принят как видимый.")

    # Согласованные пары STEP/PDF; меняется Y в геометрии, а не только подпись.
    for y,minimum in (("51",6.60),("57.59",.01),("57.60",0),("57.80",-.20)):
        cad=Path(work)/f"offset-{y}.step"
        pdf=cad.with_suffix(".pdf")
        check_output(["/usr/bin/python3","-c", """
import sys
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
body=Part.makeBox(116,72,34)
for x,y,d,h in ((32,22,10,34),(32,22,24,6),(84,float(sys.argv[3]),14,22),
                (84,float(sys.argv[3]),28,9)):
    body=body.cut(Part.makeCylinder(d/2,h,FreeCAD.Vector(x,y,34-h)))
body.removeSplitter().exportStep(sys.argv[2])
""",lib,str(cad),y])
        candidate=json.loads(check_output(["/usr/bin/python3",
            str(root/"scripts/stepped_section_geometry.py"),str(cad),"--freecad-lib",lib]))
        assert candidate["gaps_mm3"]==[0,0]
        assert round(72-candidate["ports"][1]["y"]-14,2)>0
        inputs={**req,"step_sha256":candidate["step_sha256"]}
        draw(pdf,candidate,inputs)
        if y=="51":
            assert candidate["ports"][1]["y"]==51 and g["ports"][1]["y"]==50
            assert g["step_sha256"]!=candidate["step_sha256"]
            # Даже с исходным обозначением и заполненной таблицей это другой STEP.
            for drawing,other,contract in ((pdf,g,req),(orig,candidate,inputs)):
                try:audit(drawing,other,contract)
                except ValueError as exc:assert str(exc).startswith("PDF_STEPPED_TABLE"),exc
                else:raise AssertionError("Смешаны съёмки модели с Y50 и Y51.")
        if minimum>0:
            assert audit(pdf,candidate,inputs)["linear_ligament_minima_mm"][1]["y_far"]==minimum
        else:
            try:audit(pdf,candidate,inputs)
            except ValueError as exc:
                assert str(exc)==f"PDF_STEPPED_LIGAMENT: отверстие 2, y_far, предельная перемычка {minimum:g} мм.",exc
            else:raise AssertionError(y)

    deep=deepcopy(req)
    deep["ports"][1]["depth_deviation"]="±11,90"
    pdf=Path(work)/"floor-zero.pdf"
    draw(pdf,g,deep)
    try:audit(pdf,g,deep)
    except ValueError as exc:
        assert str(exc)=="PDF_STEPPED_LIGAMENT: отверстие 2, under_blind_floor, предельная перемычка 0 мм.",exc
    else:raise AssertionError("Допустимая глубина до противоположной плоскости принята.")
print("PASS: А2, подмены вида и пары STEP/PDF, предельные боковая/донная перемычки.")
