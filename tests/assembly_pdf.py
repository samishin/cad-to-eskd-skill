"""Сборочные позиции и количества меняются в реальном PDF, а не в отчёте."""
from pathlib import Path
import json
import sys
import tempfile
import fitz
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/"scripts"))
from assembly_audit import audit

r=base/"examples/assembly-output"
m=json.loads((r/"geometry.json").read_text(encoding="utf-8"))
assy=r/"assembly.pdf"; spec=r/"specification.pdf"; csv_path=r/"specification.csv"
assert audit(assy,spec,csv_path,m)["verdict"]=="reference_pass"
f=72/25.4
def box(a,b,c,d):return fitz.Rect(a*f,b*f,c*f,d*f)
def where(p,rect):
    return [w for w in p.get_text("words") if fitz.Rect(w[:4]).intersects(rect)]
def edit(source,dest,edits):
    with fitz.open(source) as d:
        p=d[0]
        for area,value in edits:
            p.add_redact_annot(area,fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        for area,value in edits:
            p.insert_text(fitz.Point(area.x0+.35,area.y1-3.0),value,fontsize=area.height*.78)
        d.save(dest)
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    swapped=t/"swapped.pdf"
    with fitz.open(assy) as d:
        p=d[0]; a=where(p,box(229,48,238,53.5)); b=where(p,box(252,48,261,53.5))
        assert [x[4] for x in a]==["2"] and [x[4] for x in b]==["5"]
    edit(assy,swapped,[(fitz.Rect(a[0][:4]),"5"),(fitz.Rect(b[0][:4]),"2")])
    result=audit(swapped,spec,csv_path,m)
    assert result["verdict"]=="fail" and not next(c for c in result["checks"] if c["check"]=="position_2")["pass"]
    altered=t/"count.pdf"
    with fitz.open(spec) as d:
        a=where(d[0],box(162,117,170,126))
        assert [x[4] for x in a]==["2"]
    edit(spec,altered,[(fitz.Rect(a[0][:4]),"1")])
    result=audit(assy,altered,csv_path,m)
    assert result["verdict"]=="fail" and not next(c for c in result["checks"] if c["check"]=="specification_5")["pass"]
    archived=t/"qty.csv"
    archived.write_text(csv_path.read_text(encoding="utf-8-sig").replace("дистанционная;2","дистанционная;1"),encoding="utf-8-sig")
    result=audit(assy,spec,archived,m)
    assert result["verdict"]=="fail" and not next(c for c in result["checks"] if c["check"]=="csv_matches")["pass"]
    hatch=t/"shaft-hatch.pdf"
    with fitz.open(assy) as d:
        for i in range(284,302,2):
            d[0].draw_line(fitz.Point(i*f,94.6*f),fitz.Point((i+2)*f,91.4*f),color=(0,0,0),width=.9)
        d.save(hatch)
    result=audit(hatch,spec,csv_path,m)
    assert result["verdict"]=="fail" and not next(c for c in result["checks"] if c["check"]=="shaft_not_hatched")["pass"]

print("PASS: одинаковый набор позиций на чужих полках, подмена количества в PDF, ошибка CSV и ложная штриховка оси отвергнуты.")
