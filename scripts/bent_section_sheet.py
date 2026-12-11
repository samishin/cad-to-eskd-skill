"""Авторская проба ломаного А–А, не универсальная генерация чертежей."""
import argparse
import json
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
from assembly_sheet import Sheet, U
from bent_section_audit import audit
from form1_layout import form1

X,Y,Z=179,265,54


def draw(path,g,req=None,*,project_x=False,straight_trace=False,false_seam=False):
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
    if req is not None:
        requirements(s,g,req,xb)
        s.finish()
        return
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


def requirements(s,g,req,xb):
    r,t=g["radius"],g["top"]
    left,right,bottom=X-2*r,X+2*r,Z+2*t
    for x in (left,right):
        s.line((x,Z),(x,16))
    s.line((left,18),(right,18))
    s.arrow(left,18,-1,0);s.arrow(right,18,1,0)
    s.text(X,15.8,f"⌀{2*r:g} "+req["diameter_dev"],4.6)
    for y in (Z,bottom):
        s.line((left,y),(25,y))
    s.line((27,Z),(27,bottom))
    s.arrow(27,Z,0,-1);s.arrow(27,bottom,0,1)
    s.c.saveState();s.c.translate(*s.p(25,(Z+bottom)/2));s.c.rotate(90)
    s.c.setFont("Drawing",4.4*U)
    s.c.drawCentredString(0,0,f"{t:g} "+req["height_dev"])
    s.c.restoreState()

    s.line((X+2*r+4,Y),(X+2*r+12,Y))
    s.arrow(X+2*r+12,Y,1,0)
    s.text(X+2*r+16,Y+1,"X",4)
    s.line((X,Y-2*r-4),(X,Y-2*r-12))
    s.arrow(X,Y-2*r-12,0,-1)
    s.text(X+3,Y-2*r-12,"Y",4)
    s.text(X+4,Y-5,"O",3.9,False)
    s.text(X+19,394,"Вид сверху",4.4,False)

    # Выноска упирается в плоское дно, а её ломаная идёт по свободной полости.
    floor=Z+2*(t-g["ports"][1][0][1])
    tip=(xb+3,floor)
    bend=(xb+10,45)
    s.line(tip,bend);s.line(bend,(xb+42,45))
    dx,dy=tip[0]-bend[0],tip[1]-bend[1]
    h=hypot(dx,dy)
    s.arrow(*tip,dx/h,dy/h)
    s.line((xb+14,42),(xb+16,45))
    s.line((xb+16,45),(xb+20,37))
    s.text(xb+22,42,"Ra "+req["bottom_ra"],3.7,False)

    a,b=g["axes"]
    ra=g["ports"][0][0][0]
    rb,z2,_=g["ports"][1][0]
    rc,z1,_=g["ports"][1][1]
    d=req["hole_devs"]
    table=(
        ("№","X","Y","⌀ отв.","Глубина","⌀ ступени","Глубина ст."),
        ("1",f"−{abs(a[0]):g} "+d[0],"0",f"{2*ra:g} "+d[1],"Сквозное","—","—"),
        ("2",f"{b[0]:g} "+d[2],f"{b[1]:g} "+d[3],f"{2*rb:g} "+d[4],
         f"{t-z2:g} "+d[5],f"{2*rc:g} "+d[6],f"{t-z1:g} "+d[7]),
    )
    columns=(344,357,390,423,464,507,546,580)
    s.text(462,142,"Координаты и размеры отверстий, мм",4.8)
    for x in columns:
        s.line((x,150),(x,195),.28)
    for y in (150,163,179,195):
        s.line((columns[0],y),(columns[-1],y),.28)
    for y,row in zip((158,173,189),table):
        for j,label in enumerate(row):
            s.text((columns[j]+columns[j+1])/2,y,label,3.8)
    notes=(
        "За начало X, Y принят центр наружного диаметра.",
        "Отверстие 1 задаёт направление −X; Y=0 по определению.",
        "Глубины отсчитывать от верхней плоскости.",
        "1. Дно глухого отверстия 2 плоское.",
        "2. Прочие поверхности: Ra "+req["general_ra"]+".",
        "3. Заусенцы удалить.",
        "Учебный лист. Не для производства.",
    )
    for y,label in zip((211,221,231,262,273,284,316),notes):
        s.text(344,y,label,4.0,False)
    s.text(344,248,"Технические требования",4.65,False)
    form1(s,designation=req["designation"],name="Диск переходный",material=req["material"],
          scale="2:1",page_format="А2",revision=req["revision"],auxiliary=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("geometry",type=Path)
    cli.add_argument("pdf",type=Path)
    cli.add_argument("--requirements",type=Path)
    args=cli.parse_args()
    if args.pdf.exists():
        cli.error("Не перезаписываю PDF.")
    g=json.loads(args.geometry.read_text())
    with TemporaryDirectory(dir=args.pdf.parent) as work:
        candidate=Path(work)/"proof.pdf"
        req=json.loads(args.requirements.read_text()) if args.requirements else None
        draw(candidate,g,req)
        evidence=audit(candidate,g,req)
        candidate.rename(args.pdf)
    print(json.dumps(evidence,ensure_ascii=False))
