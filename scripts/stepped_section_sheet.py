"""Авторский А2: ступенчатый разрез через сквозное и глухое отверстия."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import fitz

from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1
from stepped_section_audit import features

X,Y,TOP=75,309,47
SCALE=2
COLS=(330,345,374,403,444,493,538,586)


def n(v):return f"{v:g}".replace(".",",")


def table(g,req):
    return [[str(i),n(p["x"])+" "+req["xy_deviation"],n(p["y"])+" "+req["xy_deviation"],
             "⌀"+n(p["bore"])+" "+t["bore_deviation"],
             "сквозное" if p["termination"]=="through" else n(p["depth"])+" "+t["depth_deviation"],
             "⌀"+n(p["counter"])+" "+t["counter_deviation"],
             n(p["counter_depth"])+" "+t["counter_depth_deviation"]]
            for i,(p,t) in enumerate(zip(g["ports"],req["ports"]),1)]


def draw(path,g,req,*,wrong_step=False,wrong_bore=False,wrong_table=False,swap_axes=False,drift_plan=False):
    if (g["step_sha256"]!=req["step_sha256"] or req["designation"]!="СПУРВ.0019"
            or req["revision"]!="01" or len(req["ports"])!=2):
        raise ValueError("Для этого образца требуется зафиксированная ревизия.")
    L,W,T=g["size_mm"]; a,b=g["ports"]
    right,upper,bottom=X+2*L,Y-2*W,TOP+2*T
    s=Sheet(path,594,420)
    s.rect(20,5,589,415,.65)
    s.rect(X,upper,right,Y,.60)
    def circle(x,y,r):
        s.c.setLineWidth(.60*U);s.c.circle(*s.p(x,y),r*U,stroke=1,fill=0)
    def axis(p,q):
        s.c.setDash([7*U,2*U,U,2*U]);s.line(p,q,.23);s.c.setDash()

    for i,p in enumerate((a,b),1):
        cx,cy=X+2*p["x"],Y-2*p["y"]
        # Отрицательный тест: перестроился только контур на виде, а таблица осталась старой.
        yc=cy-2 if drift_plan and i==2 else cy
        for key in ("bore","counter"):circle(cx,yc,p[key])
        axis((cx-p["counter"]-5,yc),(cx+p["counter"]+5,yc))
        axis((cx,yc-p["counter"]-5),(cx,yc+p["counter"]+5))
        endpoint=(cx+p["counter"]*.7071,cy+p["counter"]*.7071)
        bend=(cx+31,cy+35)
        s.line(endpoint,bend);s.line(bend,(cx+43,cy+35))
        dx,dy=endpoint[0]-bend[0],endpoint[1]-bend[1]
        h=(dx*dx+dy*dy)**.5
        s.arrow(*endpoint,dx/h,dy/h)
        s.text(cx+36,cy+33,str(i),4.3)
    # Правый конец и оба излома закрепляют две плоскости, а не один прямой след.
    y1=Y-2*a["y"]
    y2=Y-2*b["y"]+(35 if wrong_step else 0)
    low,high=X+2*a["x"]+a["counter"],X+2*b["x"]-b["counter"]
    xm=X+a["x"]+b["x"]
    if high-low<=1:
        raise ValueError("Нет места для излома в свободной полосе этого шаблона.")
    if not low+.5<xm<high-.5:
        xm=(low+high)/2
    left_arm,right_arm=min(7,xm-low-.5),min(7,high-xm-.5)
    for x,y,side in ((X-11,y1,-1),(right+11,y2,1)):
        lo,hi=(x-2.5,x+6) if side==-1 else (x-6,x+2.5)
        s.line((lo,y),(hi,y),.76)
        s.line((x,y+9),(x,y),.34);s.arrow(x,y,0,-1)
        s.text(x,y+15,"А",4.2)
    s.line((xm-left_arm,y1),(xm,y1),.76);s.line((xm,y1),(xm,y1-7),.76)
    s.line((xm,y2+7),(xm,y2),.76);s.line((xm,y2),(xm+right_arm,y2),.76)
    # Начало табличных координат совпадает с левым нижним углом вида.
    s.line((X,Y),(X+13,Y));s.arrow(X+13,Y,1,0);s.text(X+17,Y+1,"X",3.9)
    s.line((X,Y),(X,Y-13));s.arrow(X,Y-13,0,-1);s.text(X-4,Y-17,"Y",3.9)

    def dimx(x0,x1,y,start,label):
        for x in (x0,x1):s.line((x,start),(x,y+2))
        s.line((x0,y),(x1,y));s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0)
        s.text((x0+x1)/2,y-1.6,label,4.0)
    def dimy(y0,y1,x,start,label):
        for y in (y0,y1):s.line((start,y),(x-2,y))
        s.line((x,y0),(x,y1));s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
        s.c.saveState();s.c.translate(*s.p(x-1.65,(y0+y1)/2));s.c.rotate(90)
        s.c.setFont("Drawing",4.0*U);s.c.drawCentredString(0,0,label);s.c.restoreState()
    dl,dw,dt=req["size_deviations"]
    dimx(X,right,Y+15,Y,n(L)+" "+dl)
    dimy(upper,Y,44,X,n(W)+" "+dw)
    dimy(TOP,bottom,52,X,n(T)+" "+dt)

    x1,x2=X+2*a["x"],X+2*b["x"]
    ar,ac=a["bore"],a["counter"]
    br,bc=b["bore"],b["counter"]
    ad,bd=TOP+2*a["counter_depth"],TOP+2*b["counter_depth"]
    bfloor=bottom if wrong_bore else TOP+2*b["depth"]
    left=[(X,TOP),(x1-ac,TOP),(x1-ac,ad),(x1-ar,ad),(x1-ar,bottom),(X,bottom)]
    middle=[(x1+ar,bottom),(x1+ar,ad),(x1+ac,ad),(x1+ac,TOP),(x2-bc,TOP),
            (x2-bc,bd),(x2-br,bd),(x2-br,bfloor)]
    if not wrong_bore:
        middle.extend([(x2+br,bfloor),(x2+br,bd),(x2+bc,bd),(x2+bc,TOP),(right,TOP),(right,bottom)])
    for outline in [left,middle]+([[(x2+br,bottom),(x2+br,bd),(x2+bc,bd),(x2+bc,TOP),(right,TOP),(right,bottom)]] if wrong_bore else []):
        s.hatch(outline,1,4);s.poly(outline,.60)
    for x in (x1,x2):axis((x,TOP-5),(x,bottom+5))
    s.text((X+right)/2,26,"А–А",5)
    for i,(x,y) in enumerate(((x1,TOP+42),(x2,TOP+31)),1):s.text(x+4.5,y,str(i),3.7)
    # Локальная шероховатость плоского дна глухой ступени.
    tip=(x2+8,TOP+2*b["depth"])
    q=(305,105)
    s.line(tip,q);s.line(q,(328,105))
    dx,dy=tip[0]-q[0],tip[1]-q[1]
    h=(dx*dx+dy*dy)**.5;s.arrow(*tip,dx/h,dy/h)
    s.line((308,102),(310,105));s.line((310,105),(314,97))
    s.text(321,102,"Ra "+req["blind_bottom_ra"],3.4)

    s.text(458,68,"Таблица отверстий",5)
    headers=("№","X","Y","⌀ отв.","Глубина отв.","⌀ ступени","Глубина ступ.")
    if swap_axes:headers=(headers[0],headers[2],headers[1],*headers[3:])
    vals=table(g,req)
    if wrong_table:vals[0][4],vals[1][4]=vals[1][4],vals[0][4]
    for y in (76,89,105,121):s.line((COLS[0],y),(COLS[-1],y),.28)
    for x in COLS:s.line((x,76),(x,121),.28)
    for y,row in ((84,headers),(99,vals[0]),(115,vals[1])):
        for j,t in enumerate(row):
            cx=(COLS[j]+COLS[j+1])/2
            if " +" not in t:
                s.text(cx,y,t,3.8)
            else:
                from reportlab.pdfbase import pdfmetrics
                nom,dev=t.split(" ")
                w=pdfmetrics.stringWidth(nom,"Drawing",3.9*U)/U
                h=pdfmetrics.stringWidth(dev,"Drawing",2.65*U)/U
                origin=cx-(w+h+.5)/2
                s.text(origin,y,nom,3.9,False)
                s.text(origin+w+.5,y-1.6,dev,2.65,False)
    s.text(458,132,"Глубины от верхней плоскости",3.7)
    s.text(458,177,"Технические требования",4.5)
    for y,line in ((188,"1. Дно глухого отверстия 2 плоское."),
                   (199,"2. Прочие обработанные поверхности: Ra "+req["general_machined_ra"]+"."),
                   (210,"3. Заусенцы удалить."),
                   (230,"Учебный лист. Не для производства.")):
        s.text(331,y,line,3.8,False)
    form1(s,designation=req["designation"],name="Плита переходная",material=req["material"],
          scale="2:1",page_format="А2",revision=req["revision"],auxiliary=False)
    s.finish()


def audit(path,g,req):
    with fitz.open(path) as doc:
        page=doc[0]
        form=verify_form1(page,page_format="А2",designation=req["designation"],name="Плита переходная",
                          material=req["material"],scale="2:1",revision=req["revision"])
        # Последующие независимые измерения PDF определены ниже.
        result=features(page,g,req)
    return dict(pdf_sha256=sha256(path.read_bytes()).hexdigest(),form=form,**result,release_allowed=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path)
    cli.add_argument("requirements",type=Path)
    cli.add_argument("pdf",type=Path)
    p=cli.parse_args()
    if p.pdf.exists():
        cli.error("Не перезаписываю существующий PDF.")
    g,req=[json.loads(path.read_text(encoding="utf-8")) for path in (p.geometry,p.requirements)]
    with tempfile.TemporaryDirectory(dir=p.pdf.parent) as tmp:
        f=Path(tmp)/"drawing.pdf"
        draw(f,g,req)
        report=audit(f,g,req)
        f.rename(p.pdf)
    print(json.dumps(report,ensure_ascii=False,indent=2))
