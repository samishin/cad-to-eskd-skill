"""One A2: views from the model, true sections, and a separately parameterized flat pattern."""
import math
from pathlib import Path
import cadquery as cq
from geometry import ROOT,R,flat,xz,section,loops,sample,visible_edges
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
BA=(226,160);AA=(490,160)
MX,MY=204,280
EX,EY=88,280
FX,FY=319,252
def Bproj(p):return (BA[0]+5*p[0],BA[1]-5*p[2])
def Aproj(p):return (AA[0]+5*p[0],AA[1]-5*p[2])
def Mproj(p):return (MX+2*p[0],MY-2*p[1])
def Eproj(p):return (EX+2*p[0],EY-2*p[1])
def sections(solid):return [section(solid,(0,y,0),(0,1,0)) for y in (10,0)]
def views(solid):return [visible_edges(solid,(0,0,1),(1,0,0)),visible_edges(solid,(1,0,0),(0,0,-1))]
def projection_draw(s,edges,fn):
    for e in edges:
        p=[fn(q) for q in sample(e)]
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
def section_draw(s,edges,fn):
    for ps in [[fn(q) for q in l] for l in loops(edges)]:
        s.hatchpoly(ps[:-1])
def arrow(s,a,b):
    s.line(a,b,.3);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);s.arrow(*b,dx/m,dy/m)
def cutmark(s,y,label):
    for x,ds in ((MX-72,-1),(MX+20,1)):
        a=x+ds*4;b=x+ds*10
        s.line((a,y),(b,y),.65)
        arrow(s,(b,y+9),(b,y));s.text(b+ds*4,y+11,label,7)
def mass_contract(solid):
    return {"designation":R["designation"],"revision":R["revision"],"stage":"prototype","drawing_kind":"part","source":"calculated",
            "context_ref":"Авторский учебный образец СПУРВ.0062","volume_ref":"Объём повторно импортированного STEP",
            "density_ref":"Учебный паспорт: 7850 кг/м³","volume_mm3":f"{solid.Volume():.6f}","density_kg_m3":str(R["density_kg_m3"]),
            "display_unit":"кг","decimal_places":3}
def benddash(s,a,b):
    s.c.setDash([7*U,1.3*U,.9*U,1.3*U,.9*U,1.3*U]);s.line(a,b,.2);s.c.setDash()
def unfolded_symbol(s,x,y):
    # GOST 2.305 figure 68: circle and tangent/open arrow to the right.
    s.arc(x,y,3.2,-90,360,.25)
    s.line((x,y+3.2),(x+6,y+3.2),.25)
    s.line((x+3.8,y+1.6),(x+6,y+3.2),.25)
    s.line((x+3.8,y+4.8),(x+6,y+3.2),.25)

def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val()
    secs=sections(solid);vs=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0062 - Угольник с окном')
    s.rect(20,5,589,415,.6)
    section_draw(s,secs[0],Bproj);section_draw(s,secs[1],Aproj)
    s.text(BA[0]-65,15,'Б-Б (5:1)',7)
    s.text(AA[0]-65,15,'А-А (5:1)' if mutation!='ref' else 'Б-Б (5:1)',7)
    # Full section B-B, actual sheet material; dimensions to verified tangent planes.
    x,y=BA;X=lambda a:x+5*a;Y=lambda z:y-5*z
    s.hd(X(-36),X(0),224,Y(-10),Y(-10),'36±0,15')
    s.vd(291,Y(28),Y(0),X(10),X(10),'28±0,15')
    s.vd(35,Y(-8),Y(-10),X(-36),X(-36),'2±0,10')
    # Radius dimension from actual inner arc at 45 degrees.
    t=xz(8,45);tip=(X(t[0]),Y(t[1]))
    s.leader(tip,(235,175),(205,175),'R8±0,2')
    # Included angle: true virtual intersection of inner flat extension lines.
    cx,cy=X(8),Y(-8);r=75
    s.line((cx,Y(0)),(cx,cy),.22);s.line((X(0),cy),(cx,cy),.22)
    s.arc(cx,cy,r,90,90,.22)
    s.arrow(cx,cy-r,1,0);s.arrow(cx-r,cy,0,1)
    s.text(cx-48,cy-60,'90°±0,5°',3.6)
    # Roughness on the actual cut end at top of vertical leg.
    s.rough(X(9),Y(28),'6,3')
    # A-A: missing material in the window, separate BRep polygons. Reference angle only.
    x,y=AA;X=lambda a:x+5*a;Y=lambda z:y-5*z
    a=xz(10,45);b=xz(8,45)
    s.line((x,y),(X(a[0]),Y(a[1])),.2)
    s.line((x,y),(x,Y(-10)),.2)
    r=28;ang=math.radians(45)
    s.arc(x,y,r,-90,45,.22)
    s.arrow(x,y+r,-1,0);s.arrow(x+r*math.sin(ang),y+r*math.cos(ang),math.cos(ang),-math.sin(ang))
    s.text(x+13,y+38,'45°*' if mutation!='angle' else '55°*',3.5)
    # The cut wall end is radial; draw an address on A-A.
    tip=((X(a[0])+X(b[0]))/2,(Y(a[1])+Y(b[1]))/2)
    s.leader(tip,(526,207),(565,207),'Кромка К',3.5)
    # Main view +Z and right view +X in first-angle projection to its left.
    projection_draw(s,vs[0],Mproj);projection_draw(s,vs[1],Eproj)
    s.center((MX-78,MY),(MX+26,MY))
    s.center((EX-57,MY),(EX+25,MY))
    cutmark(s,MY,'А');cutmark(s,MY-20,'Б')
    s.vd(250,MY-40,MY+40,MX+20,MX+20,'40±0,20')
    # Unfolded pattern only the missing window dimensions (not repeating the fold/width).
    f=flat()
    if mutation=='flat_position':f['x0']+=.5;f['x1']+=.5
    if mutation=='flat_length':f['x1']-=.4
    if mutation=='flat_k':f['length']+=math.pi*.2/2;f['x1']+=math.pi*.2/4
    Q=lambda a,b:(FX+2*a,FY+2*b)
    s.text(FX+58,FY-13,'Развёртка',4.5);unfolded_symbol(s,FX+84,FY-15)
    out=[Q(0,0),Q(f['length'],0),Q(f['length'],f['width']),Q(0,f['width'])]
    hole=[Q(f['x0'],f['y0']),Q(f['x1'],f['y0']),Q(f['x1'],f['y1']),Q(f['x0'],f['y1'])]
    s.poly(out,.6);s.poly(hole,.6)
    if mutation=='bend_duplicate':
        benddash(s,Q(f['bend_center'],0),Q(f['bend_center'],f['width']))
    elif mutation=='bend_partial_duplicate':
        benddash(s,Q(f['bend_center'],0),Q(f['bend_center'],f['y0']+.4))
        benddash(s,Q(f['bend_center'],f['y1']),Q(f['bend_center'],f['width']))
    else:
        benddash(s,Q(f['bend_center'],0),Q(f['bend_center'],f['y0']))
        benddash(s,Q(f['bend_center'],f['y1']),Q(f['bend_center'],f['width']))
    s.leader(Q(f['bend_center'],5),(428,261),(477,261),'Линия сгиба',3.5)
    # Opening position and true developed length. Upper edge used for transverse coordinate.
    hx0,hy0=hole[0];hx1,hy1=hole[2]
    s.hd(FX,hx0,343,FY+80,hy1,'31±0,15')
    s.hd(hx0,hx1,352,hy1,hy1,'11,91±0,10' if mutation!='flat_text' else '13,21±0,10')
    s.vd(488,FY,hy0,FX+2*f['length'],hx1,'16±0,15')
    s.vd(488,hy0,hy1,hx1,hx1,'8±0,10')
    for yy,txt in ((346,'1. Размеры полок — от линий касания сгиба.'),
        (354,'2. Кромки окна в сгибе (К) перпендикулярны касательной плоскости.'),
        (362,'    Номинальная развёртка рассчитана с K=0,4 (учебное задание).'),
        (370,'3. Ra 3,2 на поверхностях листа без снятия материала;' if mutation!='ra' else '3. Ra 6,3 на поверхностях листа без снятия материала;'),
        (378,'    Ra 6,3 на всех торцах реза, включая окно.'),
        (386,'4. Неуказанные предельные отклонения: линейных ±0,2 мм,'),
        (394,'    углов ±1°. Заусенцы удалить. Трещины в сгибе не допускаются.'),
        (403,'* Размер для справок. Учебное задание. Не для производства.')):
        s.text(355,48+(yy-346),txt,3.5,False)
    t=s.text
    def st(x,y,w,k=3.45,center=True):t(x,y,w,k*CAP,center)
    s.text=st
    form1(s,designation=R['designation'],name='Угольник с окном',material=R['material'],scale='2:1',page_format='А2',revision=R['revision'],
          mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0062.step',ROOT/'SPURV-0062.pdf')
