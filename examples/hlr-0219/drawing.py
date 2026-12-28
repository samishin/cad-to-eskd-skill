from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
import math
def F(p):return (140+2*p[0],130-2*p[1])
def P(p):return (140+2*p[0],243-2*p[1])
def A(p):return (400+2*p[0],130-2*p[1])
def B(p):return (420+2*p[0],226-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut=None):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for loop in loops:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-3*u[0],q[1]-3*u[1]),(q[0]+3*u[0],q[1]+3*u[1]),.6)
    s.line((q[0]-6*n[0],q[1]-6*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-13*n[0],q[1]-13*n[1]+2.5,t,5)
def center(s,a,b):
    # explicitly phased strokes around centre intersection; imported helper reused locally
    from centerlines import draw_center
    draw_center(s,a,b,anchors=())
def rough(s,tip,val,el=None):
    if el is None:el=tip
    else:
        s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0219 Стакан измерительный')
    s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,p,P)
    cut(s,a,A,'no_hatch' if mut=='missing_hatch_A' else None);cut(s,b,B,'no_hatch' if mut=='missing_hatch_B' else None)
    center(s,(140,39),(140,137));center(s,(400,39),(400,55));center(s,(400,69),(400,137))
    if mut=='axis_through_bore_text':s.line((400,55),(400,69),.22)
    from centerlines import draw_center
    x,y=P((0,0));draw_center(s,(x-82,y),(x+82,y),anchors=[(x,y)]);draw_center(s,(x,y-82),(x,y+82),anchors=[(x,y)])
    x,y=B((0,0));draw_center(s,(x-82,y),(x+82,y),anchors=[(x,y)]);draw_center(s,(x,y-79),(x,y+79),anchors=[(x,y)])
    s.text(400,29,'А-А',7);s.text(420,142,'Б-Б',7)
    s.hd(80,200,25,48,48,'⌀60')
    s.vd(48,46,130,82,64,'42')
    s.vd(231,114,130,210,210,'8')
    # True outer chamfer, 2 mm on paper. Common witness x200 shared with Ø60 dimension.
    s.line((198,46),(198,33),.22);s.line((192,35),(221,35),.22);s.arrow(198,35,1,0);s.arrow(200,35,-1,0);s.text(213,33.4,'1×45°' if mut!='wrong_outer_chamfer' else '2×45°')
    # B-B horizontal section position z22.5 in the front; horizontal cut marks.
    if mut!='missing_cut_mark':
        for x in (74,207):mark(s,(x,85),(1,0),(0,1),'Б')
    # Top projection; flange diameter measured across Y, avoiding the flat.
    s.vd(48,167,319,140,140,'⌀76')
    # Flat distance x35 from rotational axis, to its visible chord.
    s.line((140,325),(140,342),.22);s.line((210,243+2*math.sqrt(38**2-35**2)),(210,342),.22)
    s.line((140,340),(210,340),.22);s.arrow(140,340,-1,0);s.arrow(210,340,1,0);s.text(175,338.4,'35')
    for x in (57,222):mark(s,(x,243),(1,0),(0,-1) if mut!='wrong_cut_direction' else (0,1),'А')
    rough(s,F((-15,0)),'Ra 3,2',(102,151))
    rough(s,P((35,-6)),'Ra 6,3',(230,280))
    # A-A section: inner seat diameter at z32 and closed floor thickness.
    s.line((358,66),(442,66),.22);s.arrow(358,66,-1,0);s.arrow(442,66,1,0);s.dtext(400,64.4,'⌀42H8' if mut=='wrong_bore_fit' else '⌀42H7',dev=('(+0,039)' if mut=='wrong_bore_fit' else '(+0,025)',''))
    s.vd(306,110,130,358,324,'10')
    # Bore mouth chamfer: actual inward cylinder ends and top edge, external arrowheads.
    s.line((442,48),(442,33),.22);s.line((444,46),(444,33),.22);s.line((435,35),(464,35),.22)
    s.arrow(442,35,1,0);s.arrow(444,35,-1,0);s.text(456,33.4,'1×45°' if mut!='wrong_inner_chamfer' else '2×45°')
    # Groove width and height from bottom. Common witness from actual groove cylindrical boundary.
    s.line((448,80),(482,80),.22);s.line((448,90),(505,90),.22);s.line((470,130),(505,130),.22)
    s.line((480,80),(480,90),.22);s.arrow(480,80,0,-1);s.arrow(480,90,0,1);s.dtext(478.2,85,'5±0,1' if mut=='wrong_width_tol' else '5±0,05',True)
    s.line((503,90),(503,130),.22);s.arrow(503,90,0,-1);s.arrow(503,130,0,1);s.dtext(501.2,110,'20',True)
    rough(s,A((-21,28)),'Ra 1,6' if mut!='swap_bore_ra' else 'Ra 3,2',(373,91))
    rough(s,A((24,22.5)),'Ra 3,2' if mut!='swap_bore_ra' else 'Ra 1,6',(411,78))
    # In horizontal section, the recess angular extent is physically exposed.
    # Radial witness from both real sector corner points. Arc outside the flange projection.
    cx,cy=B((0,0))
    def pol(r,angle):
        t=math.radians(angle);return (cx+r*math.cos(t),cy-r*math.sin(t))
    for angle in (-45,45):s.line(pol(48,angle),pol(88,angle),.22)
    s.arc(cx,cy,85,-45,90,.22)
    for angle in (-45,45):
        t=math.radians(angle);x,y=pol(85,angle)
        s.arrow(x,y,-abs(math.sin(t)),-math.copysign(math.cos(t),angle))
    s.dtext(511,226,"90°±30'" if mut!='wrong_angle_tol' else '90°±1°',True)
    # Radius points to true groove arc, not the bore diameter. The radial line lies in the cut void.
    # GOST 2.307-2011 5.13, 5.24, 5.27: separate dimension at 20 degrees,
    # never use horizontal centreline as dimension line.
    theta=0 if mut=='radius_on_axis' else 20
    t=math.radians(theta);direction=(math.cos(t),-math.sin(t));normal=(-math.sin(t),-math.cos(t))
    rad=42 if mut=='radius_wrong_arc' else 48
    tip=(420+rad*direction[0],226+rad*direction[1])
    s.line((420,226),tip,.22);s.arrow(*tip,*((-direction[0],-direction[1]) if mut=='radius_wrong_arrow' else direction))
    x=420+26*direction[0]+1.6*normal[0];y=226+26*direction[1]+1.6*normal[1]
    label='R24±0,1' if mut!='wrong_radius_tol' else 'R21±0,1'
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(0 if mut=='radius_flat_text' else theta)
    s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,label);s.c.restoreState()
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Биссектриса сектора канавки направлена','    перпендикулярно лыске фланца.', '3. Материал, сопряжения и технология не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[3]='    параллельно лыске фланца.'
    for j,t in enumerate(notes):s.text(363 if mut=='old_tt' else 407,(301 if mut=='old_tt' else 314)+7*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0219.step',ROOT/'SPURV-0219.pdf')
