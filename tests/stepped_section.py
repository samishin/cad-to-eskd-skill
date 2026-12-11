"""Приёмка А2 и подмены с тем же набором слов."""
from collections import Counter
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
manifest=json.loads((root/"examples/corpus-v1.json").read_text())
single={**manifest,"sheets":[r for r in manifest["sheets"] if r["id"]=="СПУРВ.0019"]}
assert checked(single,root,lib,"/usr/bin/python3")["verified_training_sheets"]==1

def words(pdf):
    with fitz.open(pdf) as doc:return Counter(w[4] for w in doc[0].get_text("words"))

with tempfile.TemporaryDirectory() as work:
    for key,error in (("wrong_step","PDF_STEPPED_TRACE"),
                      ("wrong_bore","PDF_STEPPED_SECTION"),("wrong_table","PDF_STEPPED_TABLE"),
                      ("swap_axes","PDF_STEPPED_TABLE: заголовок столбца 2")):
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
print("PASS: А2, два разных окончания, ступенчатый след и восемь дефектов конечного PDF.")
