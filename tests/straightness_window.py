"""Разные области допуска и видимая двухстрочная рамка."""

from collections import Counter
from fractions import Fraction as F
from math import dist, sqrt
from pathlib import Path
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from assembly_sheet import Sheet, U
from straightness_window import evaluate

BROAD=[(0,0),(300,".260"),(600,0)]
SPIKE=[(0,0),(90,0),(100,".105"),(110,0),(600,0)]
ROWS=("0,25","0,1/100")
DIV=((142,69),(176,69))
LEADER=((153,76),(153,105))


def make(path, mode=""):
    s=Sheet(path,420,297)
    s.text(65,40,"Учебная проба: область допуска прямолинейности",4,center=False)
    s.rect(61,105,361,120,.58)
    s.rect(61,134,361,149,.58)
    s.rect(133,62,176,76,.33)
    s.line((142,62),(142,76),.29)
    s.line((135,69),(140,69),.32)
    if mode!="detached":
        s.line(*DIV,.29)
    else:
        s.line((142,70.2),(176,70.2),.29)
    for i,(text,y) in enumerate(zip(reversed(ROWS) if mode=="swapped" else ROWS,(67,74))):
        s.text(159,y,text if mode!="fixed" or i==0 else "0,1",3.3)
    end=(153,134) if mode=="wrong-face" else LEADER[1]
    s.line(LEADER[0],end)
    if mode!="missing-tip":
        s.arrow(*end,0,1)
    if mode=="fixed":
        s.c.saveState()
        s.c.setDash([6*U,1.3*U,.4*U,1.3*U],0)
        s.line((211,105),(261,105),.79)
        s.c.restoreState()
    s.finish()


def zone(i):
    return fitz.Rect(*(v*U for v in (143,62+7*i,173,68+7*i)))


def chars(page,box):
    raw=page.get_text("rawdict",clip=box)
    return [ch for b in raw["blocks"] if b["type"]==0 for line in b["lines"]
            for span in line["spans"] for ch in span["chars"]]


def audit(path):
    with fitz.open(path) as doc:
        page=doc[0]
        pix=page.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv

        def ink(box):
            a,b,c,d=box
            return any(v<128 for row in range(round(4*b),round(4*d))
                       for v in pixels[row*pix.stride+round(4*a):row*pix.stride+round(4*c)])

        lines=[]
        drawings=page.get_drawings()
        for path in drawings:
            for kind,*p in path["items"]:
                if kind=="l":
                    a,b=p
                    lines.append(((a.x/U,a.y/U),(b.x/U,b.y/U)))

        def linked(edge, code):
            a,b=edge
            if not any(dist(a,v)<.04 and dist(b,w)<.04 for v,w in lines):
                raise ValueError(code+": нарушена привязка линии.")
            for f in (.2,.5,.8):
                x,y=((1-f)*a[i]+f*b[i] for i in (0,1))
                if not ink(tuple(U*v for v in (x-.32,y-.32,x+.32,y+.32))):
                    raise ValueError(code+": линия скрыта.")

        linked(DIV,"STRAIGHT_FRAME")
        linked(((142,62),(142,76)),"STRAIGHT_FRAME")
        linked(((135,69),(140,69)),"STRAIGHT_FRAME")
        for i,expected in enumerate(ROWS):
            symbols=chars(page,zone(i))
            if ("".join(ch["c"] for ch in symbols)!=expected
                or not all(ink(ch["bbox"]) for ch in symbols if not ch["c"].isspace())):
                raise ValueError("STRAIGHT_TEXT: нарушен порядок, область или видимость допуска.")
        linked(LEADER,"STRAIGHT_TARGET")
        if not any(path["fill"] is not None and len(path["items"]) in (2,3) and
                   any(dist((q.x/U,q.y/U),LEADER[1])<.04 for item in path["items"]
                       if item[0]=="l" for q in item[1:]) for path in drawings):
            raise ValueError("STRAIGHT_TARGET: наконечник на выбранном контуре отсутствует.")


def reject(call,code):
    try:
        call()
    except ValueError as exc:
        assert str(exc).startswith(code+":"), exc
    else:
        raise AssertionError("Не обнаружено: "+code)


def run(folder):
    g=evaluate(BROAD,mode="whole",limit=".25")
    assert g["status"]=="fail" and g["width_sq_mm2"]==F(".260")**2
    assert evaluate(BROAD,mode="any",limit=".10",length=100)["status"]=="pass"
    assert evaluate(BROAD,mode="any",limit=".10",length=100,budget=5)["status"]=="unconfirmed"
    assert evaluate(SPIKE,mode="whole",limit=".25")["status"]=="pass"
    for j in range(0,600,100):
        fixed=evaluate(SPIKE,mode="fixed",limit=".10",segment=(j,j+100))
        assert fixed["status"]=="pass"
        assert abs(sqrt(fixed["width_sq_mm2"])-(.0945 if j in (0,100) else 0))<1e-6
    loc=evaluate(SPIKE,mode="fixed",limit=".10",segment=(50,150))
    assert loc["width_sq_mm2"]==F(".105")**2
    assert evaluate(SPIKE,mode="fixed",limit=".105",segment=(50,150))["status"]=="pass"
    any_=evaluate(SPIKE,mode="any",limit=".10",length=100)
    assert any_["status"]=="fail" and any_["width_sq_mm2"]>F(".1")**2
    assert any_["witness_window_mm"][1]-any_["witness_window_mm"][0]==100
    assert evaluate([(0,2),(600,11)],mode="any",limit=0,length=100)["status"]=="pass"
    reject(lambda:evaluate(SPIKE,mode="any",limit=".1",length=100,segment=(0,100)),"STRAIGHT_SCOPE")

    good=folder/"reference.pdf"
    make(good)
    audit(good)
    for mutation,code in (("swapped","STRAIGHT_TEXT"),("detached","STRAIGHT_FRAME"),
                          ("wrong-face","STRAIGHT_TARGET"),("fixed","STRAIGHT_TEXT"),
                          ("missing-tip","STRAIGHT_TARGET"),
                          ("masked-slash","STRAIGHT_TEXT"),("masked-length","STRAIGHT_TEXT")):
        path=folder/f"{mutation}.pdf"
        if mutation.startswith("masked"):
            with fitz.open(good) as doc:
                page=doc[0]
                text=page.get_text()
                wanted="/" if mutation=="masked-slash" else "1"
                ch=next(c for c in chars(page,zone(1)) if c["c"]==wanted and
                        (wanted=="/" or c["bbox"][0]>159*U))
                box=fitz.Rect(ch["bbox"])
                page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
                assert page.get_text()==text
                doc.save(path)
        else:
            make(path,mutation)
        if mutation!="fixed":
            with fitz.open(good) as a,fitz.open(path) as b:
                assert Counter(w[4] for w in a[0].get_text("words"))==Counter(
                               w[4] for w in b[0].get_text("words"))
        reject(lambda:audit(path),code)
    print("PASS: минимальная полоса, все положения окна, 7 подмен рамки PDF.")


if __name__=="__main__":
    if len(sys.argv)>1:
        out=Path(sys.argv[1])
        out.mkdir(parents=True,exist_ok=True)
        run(out)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp))
