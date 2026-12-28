"""One-sheet A2, actual HLR and cut, explicit conditional internal thread."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
NAME='Гайка пазовая регулировочная'
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);assert a['layout']=='stack';return a['upper'],a['lower']
def front(p):return (145+2*p[0],115-2*p[1])
def top(p):return (145+2*p[0],242-2*p[1])
def A(p):return (413+2*p[0],115-2*p[1])
def detail(p):return (410+5*(p[0]-22),245-5*p[1])
def ordinary_entry(row):return len(row)>4 and all(abs(math.hypot(*p)-14.5)<1e-4 for p in row)
def outline(s,g,fn,suppress_entry=False):
    for line in g['sharp']+g['silhouette']:
        if suppress_entry and ordinary_entry(line):continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:path.rect(*s.p(393,70),40*U,35*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.23)
    s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0083','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0083 - '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top,suppress_entry=mutation!='show_entry_circle');section(s,a,A,wrong=mutation=='wrong_hatch')
    s.text(413,15,'А-А',4 if mutation=='small_label' else 7)
    X=lambda x:145+2*x;Z=lambda z:115-2*z;xa=lambda x:413+2*x
    # Main elevation: overall size and height.
    s.hd(X(-27),X(27),134,Z(1),Z(1),'⌀54±0,15' if mutation!='wrong_outer' else '⌀53±0,15')
    s.vd(72,Z(28),Z(0),X(-27),X(-26),'28±0,1')
    s.center((145,50),(145,123))
    # One top view, true HLR. Thin thread major diameter arc ~3/4 circle;
    # omitted physical entry chamfer circle as conventional thread end view.
    if mutation!='missing_arc':s.arc(145,242,28,40,360 if mutation=='full_arc' else 270,.22)
    s.center((82,242),(208,242),anchors=[(145,242)])
    s.center((145,179),(145,305),anchors=[(145,242)])
    for deg in (60,120):
        sx,sy=math.cos(math.radians(deg)),math.sin(math.radians(deg))
        s.center((145-62*sx,242+62*sy),(145+62*sx,242-62*sy),anchors=[(145,242)])
    # Actual opposed radial-root planes, endpoints on selected top view.
    s.hd(X(-18),X(18),318,248,248,'36±0,1' if mutation!='wrong_root_dim' else '35±0,1')
    s.text(145,327,'3 пары противоположных пазов',3.3)
    for x in (76,228):mark(s,x,242,'А',1 if mutation=='wrong_cut_direction' else -1)
    # Slot equal angular pitch: one actual angular dimension and quantity in TT.
    # At radius r, dimension endpoints correspond to central axes of slots.
    rr=69;aa=0;bb=60
    for ang in (aa,bb):
        co,si=math.cos(math.radians(ang)),math.sin(math.radians(ang));s.line((145+58*co,242-58*si),(145+72*co,242-72*si),.22)
    s.arc(145,242,rr,aa,bb-aa,.22)
    s.arrow(145+rr,242,0,1);s.arrow(145+rr*.5,242-rr*math.sqrt(3)/2,-math.sqrt(3)/2,-.5)
    # ГОСТ 2.307-2011, п.5.28, рис.34: в верхней правой зоне
    # базовая линия текста ориентирована тангенциально, со стороны выпуклости.
    s.c.saveState();s.c.translate(*s.p(145+72.5*math.sqrt(3)/2,242-72.5*.5));s.c.rotate(-60)
    s.text(0,420,'60°±0,5°' if mutation!='wrong_pitch' else '65°±0,5°',3.5)
    s.c.restoreState()
    # Detail B: actual enlarged fragment of plan (5:1), source selection thin circle.
    s.circle(189,242,17,.22);s.line((200,229),(228,210),.22);s.line((228,210),(240,210),.22);s.text(234,208,'Б',7)
    s.text(410,180,'Б (5:1)',7)
    # Keep crop visible geometry. A circle-shaped clipping boundary is retained
    # as a thin local limit, not a physical thick outline.
    s.c.saveState();path=s.c.beginPath();path.circle(*s.p(410,245),42.5*U);s.c.clipPath(path,stroke=0,fill=0)
    outline(s,t,detail,suppress_entry=True);s.c.restoreState()
    # width between two actual slot-wall edges at x=24; short arrows external.
    # Horizontal dimension would be incorrect: slot walls are horizontal.
    s.vd(460,230,260,430,430,'6',dev(.1) if mutation!='wrong_width' else dev(.2))
    s.text(410,300,'6 пазов',3.5)
    # Thin local crop boundary (circular on the original, no invented contour).
    # Longitudinal section: true pilot Ø26 thick, nominal minor/major relation.
    xleft,xright=xa(-14),xa(14)
    for x in (xleft,xright):s.line((x,60),(x,114),.22) # cones intersect nominal at z=27.5, 0.5
    s.hd(xleft if mutation!='wrong_thread_anchor' else xa(-13),xright if mutation!='wrong_thread_anchor' else xa(13),38,60,60,'M28×2-6H' if mutation!='wrong_thread' else 'M28×1,5-6H')
    s.center((413,50),(413,123))
    # Slot depth axial from top face (real z28 to floor z21), dimension outside.
    s.vd(520,Z(28),Z(21),xa(18),xa(27),'7±0,1' if mutation!='wrong_depth' else '8±0,1')
    # Two equal bore chamfers indicated by actual cone points, separately grouped.
    s.leader((xa(-13.75),Z(27.25)),(330,40),(275,40),'2 фаски 1,5±0,1×45°',3.5)
    # Body bottom outer bevel arrow at actual oblique edge.
    s.leader((xa(-26.5),Z(.5)),(326,145),(286,145),'1±0,1×45°',3.5)
    # Surface roughness and geometric tolerance on actual planar material.
    s.rough(485,Z(21),'3,2' if mutation!='wrong_ra' else '6,3')
    # Lower base datum V on bottom material edge, separated from section B.
    dx,dy=375,115
    s.poly(([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='old_planar_datum' else [(dx-1.7,dy),(dx+1.7,dy),(dx,dy+3.1)]),fill=1);s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'В',3.5)
    rough_lead(s,(450,115),(434,151),'1,6')
    # Parallelism frame to upper continuous annular top face, datum В.
    x,y=505,42;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7));s.line((x+1.8,y+5.4),(x+4.0,y+1.6),.25);s.line((x+3.7,y+5.4),(x+5.9,y+1.6),.25);s.text(x+14.5,y+5.35,'0,05',3.3);s.text(x+25.5,y+5.35,'В',3.3)
    tip=(xa(16),Z(28));bend=(481,48);s.line((505,45.5),bend,.22);s.line(bend,tip,.22);v=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*v);s.arrow(*tip,v[0]/n,v[1]/n)
    s.rough(540,31,'6,3');s.text(568,26,'(',4.0);s.text(587,26,')',4.0);s.line((572,23),(575,28),.22);s.line((575,28),(581,17),.22)
    if mutation=='TT_heading':s.text(409,306,'Технические требования',3.5,False)
    tt=[(310,'1. Общие допуски по ГОСТ 30893.1-2002 - m.'),(318,'2. Шесть одинаковых пазов симметрично по окружности. Ra 3,2 - дно всех пазов.'),(326,'3. Резьба правая, сквозная. Заусенцы удалить.'),(334,'4. Масса по условной модели резьбы.'),(342,'5. Учебное задание. Не для производства.')]
    for yy,txt in tt:s.text(409,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0083.step',ROOT/'SPURV-0083.pdf')
