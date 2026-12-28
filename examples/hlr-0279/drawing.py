"""Actual BRep HLR front/end and full removed section; enlarged local wire section."""
import math
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,sha,views
from section_geometry import cut_projection
from check_model import check_model
from sheet_style import S,U,CAP
from paper_form1_layout import form1
L=.30
def F(q):return 220+4*q[0],170-4*q[1]
def T(q):return 220+4*q[0],380-4*q[1]
def A(q):return 480+4*q[0],170-4*q[1]
def B(q):return 480+10*q[0],330-10*q[1]
@lru_cache(maxsize=2)
def actual(path,digest):
    s,g=check_model(path);f,t=views(s)
    n=g['section']['normal'];c=g['section']['center'];ang=math.atan2(n[2],n[0]);rot=s.rotate((0,0,0),(0,1,0),math.degrees(ang))
    x0=n[0]*c[0]+n[2]*c[2];u0=c[1];v0=-n[2]*c[0]+n[0]*c[2]
    # §7.10: eight separate intersections -> actual full cut, retaining the half behind the plane.
    cut=cut_projection(rot,0,x0,1,(0,1,0))
    cut['full']={k:[[(x-u0,y-v0) for x,y in row] for row in rows] for k,rows in cut['full'].items()}
    assert sha(path)==digest
    return g,f,t,cut
def outline(s,g,fn,mut=None):
    for i,line in enumerate(g['sharp']+g['silhouette']):
        if mut=='missing_outer_contour' and i==0:continue
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,loops,fn,mut=None,outline_edges=True):
    p=s.c.beginPath()
    for row in loops:
        p0=[fn(q) for q in row];p.moveTo(*s.p(*p0[0]))
        for z in p0[1:]:p.lineTo(*s.p(*z))
        p.close()
    s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
    if mut!='no_hatch':
        for k in range(0,1450,4):s.line((k,0),(k-594,594),L)
    s.c.restoreState()
    if outline_edges:
        for row in loops:
            for a,b in zip(row,row[1:]):
                if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def mark(s,q,d,mut=None):
    x,y=q;dx,dy=d
    if mut=='wrong_trace':dx,dy=-dx,-dy
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-12*dx,y-12*dy),(x,y),.30);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1)
    s.text(x-18*dx,y-18*dy+3,'А',7)
def points(g):
    return [q for row in g['sharp']+g['silhouette'] for q in row]
def extrema(f):
    ps=points(f);return min(ps,key=lambda q:q[1]),max(ps,key=lambda q:q[1])
def marks(g):
    c=g['section']['center'];n=g['section']['normal'];cx,cy=F((c[0],c[2]));t=(n[2],n[0]);d=(-n[0],n[2])
    return [((cx+(y-cy)*t[0]/t[1],y),d) for y in (54,190)]
def rows(mut=None):
    rr=[('Параметр','Значение'),('Радиус осевой линии К1, мм','14'),('Радиус осевой линии К2, мм','27'),('Число оборотов','4,25'),('Направление навивки','Правая'),
        ('Шаг средней зоны, мм','6'),('Шаг в начале К1, мм','3,5'),('Шаг в конце К2, мм','4,5'),('Начальный переход, оборотов','0,35'),('Конечный переход, оборотов','0,65'),
        ('Высота осевой линии*, мм','24,575'),('Длина осевой линии*, мм','548,156'),('Диаметр проволоки','Элемент Б')]
    if mut=='wrong_hand':rr[4]=('Направление навивки','Левая')
    if mut=='wrong_turns':rr[3]=('Число оборотов','4')
    if mut=='swap_end_ramps':rr[8],rr[9]=('Начальный переход, оборотов','0,65'),('Конечный переход, оборотов','0,35')
    if mut=='wrong_radius':rr[1]=('Радиус осевой линии К1, мм','15')
    if mut=='wrong_pitch':rr[6]=('Шаг в начале К1, мм','4,5')
    return rr
def notes(mut=None):
    n=['1. Виды и разрез — геометрические проекции STEP.','    Не условное изображение по ГОСТ 2.401-68.','2. К1 — начало; К2 — конец осевой линии.','3. Радиус оси навивки меняется линейно.','4. На переходах p=pа+(pб-pа)(3u²-2u³),','    u — доля перехода, от 0 до 1.','5. * Размеры для справок.','6. Материал, допуски, рабочие свойства','    и технология не заданы. Не для производства.']
    if mut=='wrong_law':n[4]='4. На переходах шаг изменяется скачком.'
    if mut=='invent_force':n[7]='6. Рабочая сила 100 Н.'
    return n
def render(step,pdf,mut=None):
    p=Path(step).resolve();g,f,t,cut=actual(str(p),sha(p));s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0279 Пружина коническая');s.rect(20,5,836,589,.6)
    outline(s,f,F,mut);outline(s,t,T)
    draw_center=None
    # True axis in the two actual HLR projections.
    from centerlines import draw_center
    draw_center(s,(220,52),(220,190),break_boxes=[(213,107,227,114)],width=L)
    draw_center(s,(100,380),(340,380),anchors=[(220,380)],width=L)
    draw_center(s,(220,260),(220,491),anchors=[(220,380)],width=L)
    # Exact actual envelope, derived reference rounded to 0.001 from STEP.
    lo,hi=extrema(f);p0,p1=F(lo),F(hi)
    s.vd(89,p1[1],p0[1],p1[0],p0[0],'27,573*' if mut!='wrong_height' else '27,6*')
    for q,d in marks(g):mark(s,q,d,mut)
    s.text(545,54,'А-А',7)
    loops=g['section']['full_section_loops']
    hatching(s,loops[:-1] if mut=='missing_section_loop' else loops,A,mut,outline_edges=mut=='A_section_only')
    if mut!='A_section_only':outline(s,cut['full'],A)
    # Enlarge only the actual selected wire intersection, identified on A-A.
    s.circle(480,170,10,L)
    s.leader((472.929,177.071),(446,207),(430,207),'Б',7,False)
    s.text(480,300,'Б',7);s.text(499,300,'(10:1)',3.5)
    hatching(s,[g['section']['local_section_points']],B,mut)
    draw_center(s,(458,330),(502,330),anchors=[(480,330)],width=L);draw_center(s,(480,308),(480,352),anchors=[(480,330)],width=L)
    s.hd(465,495,365,330,330,'⌀3' if mut!='wrong_wire' else '⌀3,2')
    # Address each true cap's projected centre on the actual end view.
    s.leader(T((14,0)),(253,363),(235,363),'К1' if mut!='wrong_end_label' else 'К2',4.2)
    s.leader(T((0,27)),(250,248),(271,248),'К2',4.2)
    s.text(702.5,257,'Геометрические параметры осевой линии',4.2)
    cols=(580,748,825);ys=263
    rr=rows(mut)
    for x in cols:s.line((x,ys),(x,ys+10*len(rr)),L)
    for i in range(len(rr)+1):s.line((cols[0],ys+10*i),(cols[-1],ys+10*i),L)
    for i,row in enumerate(rr):
        for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,ys+7+10*i,v,3.5)
    for i,v in enumerate(notes(mut)):s.text(652,464+i*7,v,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0279',name=R['name'],material='',scale='4:1',page_format='А1',revision='01',blank_organization=True,paper_mode=True)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0279.step',ROOT/'SPURV-0279.pdf')
