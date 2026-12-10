"""Ошибки сохраняют номинальный STEP, но меняют производственное требование."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from blind_thread_audit import audit
from blind_thread_sheet import draw

base=root/"examples/blind-thread-output"
g=json.loads((base/"geometry.json").read_text(encoding="utf-8"))
pdf=base/"drawing.pdf"
assert audit(pdf,g)["verdict"]=="reference_pass"
def failed(p,expected):
    a=audit(p,g)
    checks={r["id"] for r in a["checks"] if not r["pass"]}
    assert a["verdict"]=="fail" and set(expected)<=checks,a
u=72/25.4
def box(a,b,c,d):return fitz.Rect(a*u,b*u,c*u,d*u)
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    deeper=deepcopy(g);deeper["holes"][0]["full_profile_mm"]=18
    test=root/"depth.pdf"
    draw(test,deeper)
    failed(test,["I_cell_2","thread_vector_links"])
    print("PASS: тот же STEP с резьбой 18 вместо 16 не проходит исходную КД.")
    swapped=deepcopy(g)
    a,b=swapped["holes"]
    a["kind"]="smooth_blind";b["kind"]="internal_thread"
    for k in ("designation","major_mm","full_profile_mm"):b[k]=a.pop(k)
    test=root/"swapped.pdf"
    draw(test,swapped)
    failed(test,["I_cell_1","II_cell_1","thread_vector_links"])
    print("PASS: перенос резьбы на геометрического близнеца обнаружен.")
    with fitz.open(pdf) as d:
        p=d[0]
        zone=box(176,197.5,233,206)
        p.add_redact_annot(zone,fill=(1,1,1));p.apply_redactions(graphics=0,text=0)
        p.insert_text(fitz.Point(200*u,202.7*u),"24,55",fontsize=9.9)
        edited=root/"apex-as-cylinder.pdf";d.save(edited)
    failed(edited,["I_cell_3"])
    print("PASS: справочная глубина до вершины не заменяет цилиндрическую.")
    with fitz.open(pdf) as d:
        d[0].draw_rect(box(240.8,131.77,261.3,132.28),color=None,fill=(1,1,1))
        hidden=root/"hidden-line.pdf";d.save(hidden)
    failed(hidden,["I_visible_full_profile_mark"])
    print("PASS: маска, скрывающая границу полной резьбы, выявлена даже при сохранённых векторах.")
