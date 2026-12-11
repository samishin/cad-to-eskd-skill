"""Регрессии основного листа и привязки реквизитов при неизменных словах."""
from collections import Counter
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1

fields=dict(page_format="А4",designation="СПУРВ.ТЕСТ",name="Плита",material="Сталь 45",scale="1:1",revision="01")

def make(pdf,w,h,format,*,swap=False,offset=0):
    s=Sheet(pdf,w,h)
    s.rect(20+offset,5,w-5,h-5,.6)
    data={**fields,"page_format":format}
    if swap:
        data["designation"],data["name"]=data["name"],data["designation"]
    form1(s,**data,auxiliary=False)
    s.finish()

def rejected(path,required_format,rule):
    with fitz.open(path) as doc:
        try: verify_form1(doc[0],**{**fields,"page_format":required_format})
        except ValueError as exc: assert str(exc).startswith(rule+":"), exc
        else: raise AssertionError(f"{path.name}: принята подмена {rule}")

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    for page_format,w,h in [("А4",210,297),("А3",420,297),("А3",297,420),("А2",594,420)]:
        path=folder/f"{w}-{h}.pdf"
        make(path,w,h,page_format)
        with fitz.open(path) as doc:
            assert verify_form1(doc[0],**{**fields,"page_format":page_format})["page_mm"]==[w,h]

    good=folder/"210-297.pdf"
    for filename,w,h,fmt,kwargs,rule in (
        ("wrong-cell",210,297,"А4",{"swap":True},"PDF_FORM1_FIELD"),
        ("wrong-margin",210,297,"А4",{"offset":2},"PDF_FRAME"),
        ("rotated",297,210,"А4",{},"PDF_FORMAT"),
    ):
        p=folder/f"{filename}.pdf"
        make(p,w,h,fmt,**kwargs)
        rejected(p,fmt,rule)
        if filename=="wrong-cell":
            with fitz.open(good) as a,fitz.open(p) as b:
                assert Counter(w[4] for w in a[0].get_text("words"))==Counter(w[4] for w in b[0].get_text("words"))

    for name,box,rule in (("masked-material",(91,282,149,291),"PDF_FORM1_FIELD"),
                          ("masked-frame",(19,50,21,100),"PDF_FRAME")):
        path=folder/f"{name}.pdf"
        with fitz.open(good) as doc:
            page=doc[0]
            text=page.get_text()
            page.draw_rect(fitz.Rect(*(v*U for v in box)),color=None,fill=(1,1,1),overlay=True)
            assert page.get_text()==text
            doc.save(path)
        rejected(path,"А4",rule)
    with fitz.open(good) as doc:
        p=folder/"cropped.pdf"
        doc[0].set_cropbox(fitz.Rect(0,0,(210-2)*U,297*U))
        doc.save(p)
    rejected(p,"А4","PDF_FORMAT")

spec=json.loads(check_output([sys.executable,str(ROOT/"scripts/form1_layout.py"),
    str(ROOT/"examples/bearing-cup/drawing.pdf"),"--format","А2","--designation","СПУРВ.0018",
    "--name","Стакан подшипника","--scale","2:1","--material","Сталь 20Х","--revision","03"],text=True))
assert "35" in spec["fields_checked"] and not spec["approval_checked"]
print("PASS: А4–А2, поля, рамка и графы; перестановка, маски, обрезка и ориентация отклоняются.")
