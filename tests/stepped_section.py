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

def read_variant(cad, parameters):
    check_output(["/usr/bin/python3","-c", """
import sys
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
x2,y2,d1,d2=map(float,sys.argv[3:])
body=Part.makeBox(116,72,34)
for x,y,d,h in ((32,22,10,34),(32,22,d1,6),(x2,y2,14,22),(x2,y2,d2,9)):
    body=body.cut(Part.makeCylinder(d/2,h,FreeCAD.Vector(x,y,34-h)))
body.removeSplitter().exportStep(sys.argv[2])
""",lib,str(cad),*map(str,parameters)])
    return json.loads(check_output(["/usr/bin/python3",
        str(root/"scripts/stepped_section_geometry.py"),str(cad),"--freecad-lib",lib]))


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
        candidate=read_variant(cad,(84,y,24,28))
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
    near=read_variant(Path(work)/"near.step",(58.6,30.75,26,26))
    assert near["gaps_mm3"]==[0,0]
    near_req=deepcopy(req)
    near_req["step_sha256"]=near["step_sha256"]
    for row in near_req["ports"]:
        row["counter_deviation"]="+0,25"
    for xy,expected in (("±0,10",None),("±0,70","касание"),("±0,80","пересечение")):
        near_req["xy_deviation"]=xy
        pdf=Path(work)/f"near-{xy}.pdf"
        draw(pdf,near,near_req)
        if expected is None:
            checked_near=audit(pdf,near,near_req)
            assert abs(checked_near["counterbore_pair_minimum_mm"]-1.5)<1e-10
            assert min(min(row.values()) for row in checked_near["linear_ligament_minima_mm"])>8
        else:
            try:audit(pdf,near,near_req)
            except ValueError as exc:
                assert str(exc).startswith(f"PDF_STEPPED_PAIR: верхние ступени 1–2: {expected}"),exc
                assert str(exc).endswith("0 мм." if expected=="касание" else "-0.247644 мм."),exc
            else:raise AssertionError(xy)

    # Между проекциями X44–45 есть место, но середина осей X45,5 вне полосы.
    asym=read_variant(Path(work)/"asym.step",(59,49,24,28))
    assert asym["gaps_mm3"]==[0,0]
    asym_req={**req,"step_sha256":asym["step_sha256"]}
    pdf=Path(work)/"asym.pdf"
    draw(pdf,asym,asym_req)
    assert audit(pdf,asym,asym_req)["jog_x_on_sheet_mm"]==164
print("PASS: А2, подмены STEP/PDF, предельные перемычки и излом между проекциями.")
