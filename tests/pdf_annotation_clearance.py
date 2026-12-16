"""Реальный PDF .0041, локальная помеха и отсутствие ложной отметки «чисто»."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from back_counterbore_sheet import ANNOTATION_ZONES, audit
from pdf_annotation_clearance import inspect,PT

case=ROOT/"examples/back-counterbore"
source=case/"drawing.pdf"
label="4 скругл. R4 ±0,15"
req=json.loads((case/"requirements.json").read_text())
geom={"bore_cylinders":[[5.5,0,22,28,39],[12,22,30,28,39]],
      "mounting_through_z":[{"center_xy_mm":[95,y],"diameter_mm":9,"ends_z_mm":[0,72]} for y in (18,56)]}

with fitz.open(source) as doc:
    result=inspect(doc[0],ANNOTATION_ZONES)
    assert all(r["state"]=="clear_for_checked_strokes" for r in result["results"])
    bx=doc[0].search_for(label)[0]
assert audit(source,geom,req)["annotation_layout_zones"]==3

with TemporaryDirectory() as d:
    dst=Path(d)
    for mode,y,expected in [
        ("cross",(bx.y0+bx.y1)/2,"line_crosses_text"),
        ("edge",bx.y0-.05*PT,"near_text_edge"),
        ("clear",bx.y0-2*PT,"clear_for_checked_strokes"),
    ]:
        out=dst/(mode+".pdf")
        with fitz.open(source) as original:
            page=original[0]
            before=page.get_text()
            page.draw_line((bx.x0-2,y),(bx.x1+2,y),color=(0,0,0),width=.4)
            assert page.get_text()==before
            original.save(out)
        with fitz.open(out) as rendered:
            check=inspect(rendered[0],ANNOTATION_ZONES)
        assert check["results"][0]["state"]==expected, check
        if mode!="clear":
            try:
                audit(out,geom,req)
            except ValueError as ex:
                assert "COUNTERBORE_PDF_LAYOUT" in str(ex)
            else:
                raise RuntimeError("Наложение не отклонено.")
    with fitz.open(source) as doc:
        page=doc[0]
        res=inspect(page,{"несуществующая подпись":[120,69,178,89]})
        assert res["results"][0]["state"]=="missing_or_ambiguous"
        page.insert_text((bx.x1-10,(bx.y0+bx.y1)/2), "COLLISION", fontsize=8)
        res=inspect(page,ANNOTATION_ZONES)
        assert res["results"][0]["state"]=="text_boxes_overlap", res
    cfg=dst/"zones.json";cfg.write_text(json.dumps(ANNOTATION_ZONES))
    out=subprocess.run([sys.executable,str(ROOT/"scripts/pdf_annotation_clearance.py"),
                        str(dst/"edge.pdf"),str(cfg),"--crops",str(dst/"crops")],
                       capture_output=True,text=True)
    assert out.returncode==1 and (dst/"crops/zone-01.png").stat().st_size>0
print("PASS: текст прежний; пересечение, касание и текстовое наложение выявлены; рядом — без срабатывания.")
