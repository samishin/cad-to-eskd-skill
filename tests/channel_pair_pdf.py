"""Два одинаковых Ø8: реальные подмены в PDF, не в протоколе генератора."""
from collections import Counter
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
src=root/"examples/demo-pair/housing"
sheet=src/"drawing.pdf"

def verify(path,lib):
    sys.path.insert(0,lib)
    func=runpy.run_path(str(root/"scripts/housing.py"))["verify_pdf"]
    g=json.loads((src/"report.json").read_text())["housing"]
    try:
        func(path,g)
    except RuntimeError as err:
        print(str(err))
        raise SystemExit(3)
    print(g["pdf_checks"]["cell_words_have_visible_ink"])

if sys.argv[1]=="--check":
    verify(Path(sys.argv[2]),sys.argv[3])
    raise SystemExit(0)

import fitz
def extract(page):
    return Counter(t[4] for t in page.get_text("words"))

def check(p,msg=None):
    cmd=["/usr/bin/python3",__file__,"--check",str(p),sys.argv[1]]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=35)
    if msg:
        assert r.returncode==3 and msg in r.stdout, (r.stdout,r.stderr)
    else:
        assert r.returncode==0 and "True" in r.stdout,(r.stdout,r.stderr)

s=72/25.4
def mm(*v):return fitz.Rect(*[z*s for z in v])
check(sheet)
with tempfile.TemporaryDirectory() as work:
    p=Path(work)/"swapped.pdf"
    with fitz.open(sheet) as doc:
        page=doc[0]
        before=extract(page)
        # Сохраняем диаметры, номера, виды и все слова PDF; меняем окончания местами.
        one=mm(219,300.2,270,306.8)
        two=mm(219,320,270,326.6)
        assert page.get_text(clip=one).strip()=="В канал 4"
        assert page.get_text(clip=two).strip()=="Дно"
        for region in (one,two):
            page.add_redact_annot(region+(.5,.4,-.5,-.4),fill=(1,1,1))
        page.apply_redactions(graphics=0,text=0)
        font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        for region,label in ((one,"Дно"),(two,"В канал 4")):
            page.insert_text((region.x0+4,region.y0+12),label,fontname="demo",fontfile=font,fontsize=8)
        assert extract(page)==before
        doc.save(p)
    check(p,"ячейка «Дно» вместо «В канал 4»")
    hidden=Path(work)/"hidden.pdf"
    with fitz.open(sheet) as doc:
        page=doc[0]
        before=extract(page)
        page.draw_rect(one+(.6,.5,-.6,-.5),color=None,fill=(1,1,1),overlay=True)
        assert extract(page)==before
        doc.save(hidden)
    check(hidden,"не виден текст")
with tempfile.TemporaryDirectory() as work:
    for text,box in (("±0,05",mm(96,163,124,172)),("3,2",mm(72,159,96,173))):
        missing=Path(work)/("missing_"+text+".pdf")
        with fitz.open(sheet) as doc:
            p=doc[0]
            r=p.search_for(text,clip=box)
            assert len(r)==1,(text,r)
            p.add_redact_annot(r[0],fill=(1,1,1))
            p.apply_redactions(graphics=0,text=0)
            doc.save(missing)
        check(missing,"В–В: в зоне")
with tempfile.TemporaryDirectory() as work:
    # Не меняем входной STEP и ни одного числа. Подменяем только ссылку/условный знак.
    for value in ("См. А–А","—"):
        wrong=Path(work)/f"wrong_{len(value)}.pdf"
        with fitz.open(sheet) as doc:
            p=doc[0]
            box=mm(132,306.8,161,313.4)
            assert p.get_text(clip=box).strip()=="См. В–В"
            before=[w[4] for w in p.get_text("words") if any(c.isdigit() for c in w[4])]
            p.add_redact_annot(box+(.4,.4,-.4,-.4),fill=(1,1,1))
            p.apply_redactions(graphics=0,text=0)
            p.insert_text((box.x0+4,box.y0+12),value,fontname="demo",fontfile=font,fontsize=8)
            assert before==[w[4] for w in p.get_text("words") if any(c.isdigit() for c in w[4])]
            doc.save(wrong)
        check(wrong,f"ячейка «{value}» вместо «См. В–В»")
    missing=Path(work)/"missing-AA.pdf"
    with fitz.open(sheet) as doc:
        p=doc[0]
        g=json.loads((src/"report.json").read_text())["housing"]
        item=next(i for i in g["section"]["diameters_pdf"] if i["hole"]==4)
        boxes=p.search_for("±0,05",clip=mm(*item["box"]))
        assert len(boxes)==1
        p.add_redact_annot(boxes[0],fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        doc.save(missing)
    check(missing,"А–А, канал 4")
print("PASS: ошибки окончания, видимости, ссылок и допусков выявлены в конечном PDF.")
