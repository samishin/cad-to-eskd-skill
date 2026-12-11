"""Авторская проба ломаного А–А, не универсальная генерация чертежей."""
import argparse
import json
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
from assembly_sheet import Sheet, U
from bent_section_audit import audit

X,Y,Z=179,265,54


def draw(path,g,*,project_x=False,straight_trace=False,false_seam=False):
    s=Sheet(path,594,420)
    s.rect(20,5,589,415,.6)
    R,T=g["radius"],g["top"]
    def circle(x,y,r):
        s.c.setLineWidth(.6*U)
        s.c.circle(*s.p(x,y),2*r*U,stroke=1,fill=0)
    def axis(p,q):
        s.c.setDash([7*U,2*U,U,2*U])
        s.line(p,q,.23)
        s.c.setDash()
    def probe(r,d):
        return X+r*d[0],Y-r*d[1]
    circle(X,Y,R)
    axis((X-2*R-4,Y),(X+2*R+4,Y))
    axis((X,Y-2*R-4),(X,Y+2*R+4))
    for k,((x,y),ports) in enumerate(zip(g["axes"],g["ports"]),1):
        cx,cy=probe(2,(x,y))
        r=max(p[0] for p in ports)
        for radius,_,_ in ports:
            circle(cx,cy,radius)
        axis((cx-2*r-4,cy),(cx+2*r+4,cy))
        axis((cx,cy-2*r-4),(cx,cy+2*r+4))
        end=(cx+r*1.414,cy+r*1.414)
        s.line(end,(cx+24,cy+31))
        s.line((cx+24,cy+31),(cx+35,cy+31))
        s.text(cx+29,cy+29,str(k),3.7)
    for d in (g["branches"][0],(1,0) if straight_trace else g["branches"][1]):
        s.line((X,Y),probe(8,d),.8)
        s.line(probe(2*R+3,d),probe(2*R+13,d),.8)
        dx,dy=(0,-1) if d[0]<0 else (-d[1],-d[0])
        x,y=probe(2*R+6,d)
        s.line((x-9*dx,y-9*dy),(x,y),.32)
        s.arrow(x,y,dx,dy)
        s.text(x-14*dx,y-14*dy+1,"А",4.4)

    a,b=g["axes"]
    pos=a[0], b[0] if project_x else hypot(*b)
    xa,xb=(X+2*x for x in pos)
    ra,_,_=g["ports"][0][0]
    rb,bottom,step=g["ports"][1][0]
    rc,_,_=g["ports"][1][1]
    al,ar=xa-2*ra,xa+2*ra
    bl,br=xb-2*rb,xb+2*rb
    cl,cr=xb-2*rc,xb+2*rc
    left,right,bottom_y=X-2*R,X+2*R,Z+2*T
    z1,z2=Z+2*(T-step),Z+2*(T-bottom)
    for poly in (
        [(left,Z),(al,Z),(al,bottom_y),(left,bottom_y)],
        [(ar,Z),(cl,Z),(cl,z1),(bl,z1),(bl,z2),(br,z2),(br,z1),(cr,z1),(cr,Z),(right,Z),
         (right,bottom_y),(ar,bottom_y)],
    ):
        s.hatch(poly,1,4)
        s.poly(poly,.6)
    if false_seam:
        s.line((X,Z),(X,bottom_y),.6)
    for x in (xa,X,xb):
        axis((x,Z-5),(x,bottom_y+5))
    s.text(X,38,"А–А",5)
    s.text(405,34,"Проба ломаного разреза",5,False)
    s.text(405,44,"СПУРВ • Учебный лист",4,False)
    s.text(405,53,"А2   2:1   Не для производства",4,False)
    # Таблица номиналов нужна для проверки геометрии, а не для назначения допусков.
    s.text(345,194,"Номиналы, мм",4.5,False)
    for j,line in enumerate((
        f"Наружный диаметр ⌀{2*R:g}; высота {T:g}",
        "Координаты от центра O на виде сверху",
        f"1: X{a[0]:g}; Y{a[1]:g}; ⌀{2*ra:g} сквозное",
        f"2: X{b[0]:g}; Y{b[1]:g}; ⌀{2*rb:g} глубина {T-bottom:g}",
        f"Цековка 2: ⌀{2*rc:g} глубина {T-step:g}",
        "Глубины — от верхней плоскости",
        "Допуски и требования к поверхностям не заданы",
    )):
        s.text(345,208+j*10,line,3.8,False)
    s.text(X+4,Y-5,"O",3.9,False)
    s.finish()


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path)
    cli.add_argument("pdf",type=Path)
    args=cli.parse_args()
    if args.pdf.exists():
        cli.error("Не перезаписываю PDF.")
    g=json.loads(args.geometry.read_text())
    with TemporaryDirectory(dir=args.pdf.parent) as work:
        candidate=Path(work)/"proof.pdf"
        draw(candidate,g)
        evidence=audit(candidate,g)
        candidate.rename(args.pdf)
    print(json.dumps(evidence,ensure_ascii=False))
