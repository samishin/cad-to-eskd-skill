"""Приёмка двух листов по реальному вектору PDF и заливке полости В–В."""
import json
from pathlib import Path
import runpy
import tempfile
import zipfile
from xml.etree import ElementTree as ET
import fitz

root=Path(__file__).resolve().parents[1]
src=root/"examples/demo-pair"
f=25.4/72
with fitz.open(src/"shaft/drawing.pdf") as doc:
    paths=doc[0].get_drawings()
    dim_lines=set()
    contours=set()
    dashed_axis=set()
    explicit=[]
    for path in paths:
        w=round((path.get("width") or 0)*f,2)
        for seg in path["items"]:
            if seg[0]!="l": continue
            _,a,b=seg
            if abs(a.y-b.y)>.03:continue
            y=a.y*f
            span=abs(a.x-b.x)*f
            if w==.25 and 50<y<100 and span>21 and min(a.x,b.x)*f<50:
                dim_lines.add(round(y,2))
            if w==.6 and 100<y<135 and span>16:
                contours.add(round(y,2))
            if 135.9<y<136.1 and .20<=w<=.30:
                if path["dashes"] not in (None,"[] 0"):dashed_axis.add(w)
                else:explicit.append(tuple(sorted((a.x*f,b.x*f))))
    d=sorted(dim_lines)
    assert len(d)==5 and min(b-a for a,b in zip(d,d[1:]))>=7
    shaft=json.loads((src/"shaft/report.json").read_text())["shaft"]
    if "axis_strokes" in shaft:
        ax=shaft["axis_strokes"];cx,cy=ax["center_mm"]
        expected=sorted((cx+a,cx+b) for a,b in ax["segments_local_mm"])
        explicit.sort()
        assert len(explicit)==len(expected) and not dashed_axis
        assert all(max(abs(a-c),abs(b-d))<.08 for (a,b),(c,d) in zip(explicit,expected))
        length=[b-a for a,b in explicit]
        assert all(5-.04<=l<=30+.04 or .45<=l<=.65 for l in length)
        assert min(length[0],length[-1])>=4.96
    else:assert dashed_axis
    assert min(contours)-max(d)>=10,(d,contours)
    print("A4: контур 0,60 и размерные 0,25 мм; между осевыми размерными линиями",round(min(b-a for a,b in zip(d,d[1:])),2),"мм")
r=json.loads((src/"housing/report.json").read_text())["housing"]["detail_section"]
assert r["hole"]==3 and r["shoulder_depth_mm"]==6 and r["bottom_depth_mm"]==22
with zipfile.ZipFile(src/"housing/drawing.FCStd") as z:
    xml=ET.fromstring(z.read("Document.xml"))
assert sum(x.get("type")=="TechDraw::DrawViewSection" for x in xml.findall("./Objects/Object"))==2
as_gray=runpy.run_path(str(root/"scripts/academic_audit.py"))["Gray"]
with tempfile.TemporaryDirectory() as work:
    damaged=Path(work)/"bad.pdf"
    with fitz.open(src/"housing/drawing.pdf") as doc:
        page=doc[0]
        assert "В–В (канал 3)" in page.get_text()
        a=fitz.Rect(*[v/f for v in r["ink_probes"]["lower_void"]])
        page.draw_rect(a,color=None,fill=(0,0,0),overlay=True)
        doc.save(damaged)
    assert as_gray(damaged).ratio(r["ink_probes"]["lower_void"])>.95
    audit=runpy.run_path(str(root/"scripts/housing_detail_section.py"))["audit_pdf"]
    try:audit(damaged,r,as_gray(damaged))
    except RuntimeError as err:assert "В–В" in str(err)
    else:raise AssertionError("Испорченный разрез В–В ошибочно принят.")
    assert r["pdf_ink"]["lower_void"]<.018 and r["pdf_ink"]["bottom_material"]>=.03
print("A2: один лист и два нативных разреза; штриховка не закрывает полость.")
