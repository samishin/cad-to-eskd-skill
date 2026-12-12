"""Номинальный STEP одинаков, но рамка меняет критерий приёмки."""
from fractions import Fraction as F
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from assembly_sheet import Sheet,U
from taper_contract import DIAMETER,POSITION,evaluate

CAD=r"""
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
folder=Path(sys.argv[2])
def read_body(path):
    body=Part.read(str(path))
    assert body.isValid() and len(body.Solids)==1
    cone,=[f for f in body.Faces if isinstance(f.Surface,Part.Cone)]
    assert len(body.Faces)==3 and abs(abs(cone.Surface.Axis.z)-1)<1e-8
    ends=sorted((round(e.Curve.Center.z,6),round(2*e.Curve.Radius,6))
                for e in body.Edges if isinstance(e.Curve,Part.Circle))
    (base,large),(top,small)=ends
    z=10
    q=[V(x,y,z) for x,y in ((-25,-25),(25,-25),(25,25),(-25,25),(-25,-25))]
    s=body.common(Part.Face(Part.makePolygon(q)))
    d,=[round(2*e.Curve.Radius,6) for e in s.Edges if isinstance(e.Curve,Part.Circle)]
    return [large,small,top-base,d]
out={}
for um in (0,-50,-30,30,50,60,65):
    p=folder/f"cone-{um}.step"
    delta=um/1000
    Part.makeCone((40+delta)/2,(36+delta)/2,40).exportStep(str(p))
    out[um]=read_body(p)
print(json.dumps(out))
"""


def draw(path,g,mode,*,move_box=False,wrong_face=False,mirror_sign=False,white_cover=False):
    large,small,L,d=g
    s=Sheet(path,297,210)
    s.rect(20,5,292,205,.6)
    Z,X=96,57
    end=X+2*L
    section=X+20
    s.poly([(X,Z-large),(end,Z-small),(end,Z+small),(X,Z+large)],.6)
    s.c.setDash([7*U,2*U,U,2*U]);s.line((X-8,Z),(end+8,Z),.22)
    s.line((section,Z-d-4),(section,Z+d+4),.22);s.c.setDash()
    # Номинальная плоскость и ширина по двум образующим.
    y=153
    base=end if wrong_face else X
    s.line((base,Z+large),(base,y+3))
    s.line((section,Z+d),(section,y+3))
    s.line((base,y),(section,y))
    s.arrow(base,y,-1 if base<section else 1,0);s.arrow(section,y,1 if base<section else -1,0)
    s.text(67,y-3,"10" if mode==DIAMETER else "10 ±0,300",4)
    xx=158
    for v in (Z-d,Z+d):s.line((section,v),(xx+4,v))
    s.line((xx,Z-d),(xx,Z+d));s.arrow(xx,Z-d,0,-1);s.arrow(xx,Z+d,0,1)
    s.text(182,96,"⌀39 ±0,060" if mode==DIAMETER else "⌀39",4)
    s.line((158,99),(202,99))
    frame_y=148 if (mode==DIAMETER)!=move_box else 95
    bx,by=(67,148) if frame_y==148 else (182,95)
    s.rect(bx-8,by-4,bx+8,by+4,.3)
    # Правый конец знака должен смотреть к меньшему диаметру.
    a,b,c=(89,39),(89,31),(104,35)
    if mirror_sign:a,b,c=(104,39),(104,31),(89,35)
    s.line(a,b,.32);s.line(b,c,.32);s.line(c,a,.32)
    s.text(115,37,"1:10",4)
    s.line((108,40),(96,58),.24)
    s.text(255,43,"Учебная проба",4.4)
    s.text(255,55,"Не для производства",3.9)
    if white_cover:
        s.c.setFillColorRGB(1,1,1)
        s.c.rect(*s.p(bx-2,by-3.65),4*U,.75*U,stroke=0,fill=1)
    s.finish()


def audit(path,g,mode):
    if mode not in {DIAMETER,POSITION}:
        raise ValueError("TAPER_CONTRACT")
    with fitz.open(path) as doc:
        page,=doc
        large,small,L,d=g
        def canon(a,b):
            return tuple(sorted((tuple(round(x,3) for x in a),tuple(round(x,3) for x in b))))
        def xy(p):
            return p.x/U,p.y/U
        lines=set()
        wide=set()
        for q in page.get_drawings():
            if q["type"]!="s":
                continue
            flags=q["width"]>.49*U
            part=[]
            for e in q["items"]:
                if e[0]=="l":part.append(tuple(map(xy,e[1:])))
                if e[0]=="re":
                    r=e[1]
                    corners=list(map(xy,(r.tl,r.tr,r.br,r.bl)))
                    part.extend(zip(corners,corners[1:]+corners[:1]))
            if part and q.get("closePath"):
                part.append((part[-1][1],part[0][0]))
            for a,b in part:
                if a!=b:
                    (wide if flags else lines).add(canon(a,b))
        X,Z=57,96
        p=((X,Z-large),(X+2*L,Z-small),(X+2*L,Z+small),(X,Z+large))
        if not all(canon(a,b) in wide for a,b in zip(p,p[1:]+p[:1])):
            raise ValueError("PDF_TAPER_CONTOUR")
        def border(x,y):
            c=((x-8,y-4),(x+8,y-4),(x+8,y+4),(x-8,y+4))
            return all(canon(a,b) in lines for a,b in zip(c,c[1:]+c[:1]))
        framed=[border(67,148),border(182,95)]
        if framed!=[mode==DIAMETER,mode==POSITION]:
            raise ValueError("PDF_TAPER_FRAME")
        pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def ink(x,y):
            xp,yp=round(x*U*3),round(y*U*3)
            return any(pix.pixel(xp+i,yp+j)[0]<145 for i in (-1,0,1) for j in (-1,0,1))
        x,y=(67,148) if mode==DIAMETER else (182,95)
        for k in (-6,-4,-2,0,2,4,6):
            if not all(ink(*p) for p in ((x+k,y-4),(x+k,y+4),(x-8,y+k/2),(x+8,y+k/2))):
                raise ValueError("PDF_TAPER_VISIBLE_FRAME")
        if not all(canon(a,b) in lines for a,b in (((X,Z+large),(X,156)),((77,Z+d),(77,156)),
                   ((57,153),(77,153)),((77,Z-d),(162,Z-d)),((77,Z+d),(162,Z+d)),((158,99),(202,99)))):
            raise ValueError("PDF_TAPER_BINDING")
        sign=((89,39),(89,31),(104,35)) if large>small else ((104,39),(104,31),(89,35))
        if not all(canon(a,b) in lines for a,b in zip(sign,sign[1:]+sign[:1])):
            raise ValueError("PDF_TAPER_SIGN")
        for a,b,c,d,expected in ((51,135,85,149,"10" if mode==DIAMETER else "10 ±0,300"),
                                 (165,87,201,97,"⌀39 ±0,060" if mode==DIAMETER else "⌀39"),
                                 (109,30,123,38,"1:10")):
            if page.get_textbox(fitz.Rect(a*U,b*U,c*U,d*U)).strip()!=expected:
                raise ValueError("PDF_TAPER_SIZE")


def expect_error(code,f,*args):
    try:
        f(*args)
    except ValueError as exc:
        assert str(exc).startswith(code),exc
    else:
        raise AssertionError(code)


def run(w, lib):
    g=json.loads(check_output(["/usr/bin/python3","-c",CAD,lib,str(w)]))
    for delta,parts in g.items():
        shift=F(delta)/1000
        assert F(str(parts[3]))==39+shift
        for mode,nominal,tol in ((DIAMETER,F(39),"0.060"),(POSITION,F(10),"0.300")):
            out=evaluate(*parts[:3],mode=mode,diameter=39,plane=10,half_tolerance=tol)
            assert out["actual_mm"]==nominal+shift*(1 if mode==DIAMETER else 10)
            assert out["pass"]==(abs(out["delta_mm"])<=F(tol))
    actual=g["50"]
    dia=evaluate(*actual[:3],mode=DIAMETER,diameter=39,plane=10,half_tolerance="0.060")
    pos=evaluate(*actual[:3],mode=POSITION,diameter=39,plane=10,half_tolerance="0.300")
    assert dia["pass"] and not pos["pass"]
    expect_error("TAPER_CONTRACT",audit,w/"ignored.pdf",g["0"],None)
    base=w/"diameter.pdf"
    draw(base,g["0"],DIAMETER);audit(base,g["0"],DIAMETER)
    b=w/"position.pdf"
    draw(b,g["0"],POSITION);audit(b,g["0"],POSITION)
    for fault,code in (("move_box","PDF_TAPER_FRAME"),("wrong_face","PDF_TAPER_BINDING"),
                       ("mirror_sign","PDF_TAPER_SIGN"),("white_cover","PDF_TAPER_VISIBLE_FRAME")):
        bad=w/(fault+".pdf")
        draw(bad,g["0"],DIAMETER,**{fault:True})
        with fitz.open(base) as a,fitz.open(bad) as z:
            assert a[0].get_text()==z[0].get_text()
        expect_error(code,audit,bad,g["0"],DIAMETER)
    print("PASS: семь STEP, два условия на одной геометрии, четыре мутации векторного PDF.")


if __name__=="__main__":
    if len(sys.argv)==3:
        w=Path(sys.argv[2]).resolve();w.mkdir(parents=True,exist_ok=True)
        run(w,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as work:
            run(Path(work),sys.argv[1])
