"""One A2 civil formed cup: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (125+2*p[0],100-2*p[1])
def top(p):return (125+2*p[0],230-2*p[1])
def A(p):return (365+2*p[0],120-2*p[1])
def B(p):return (320+2*p[0],235-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def cut(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    outline(s,g['full'],fn)
def mark(s,x,y,t,direction,horizontal,label):
    if horizontal:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,label)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+2,t,label)
def rough(s,x,y,val):
    s.rough(x,y,val);s.line((x-2.5,y-4),(x+2.3,y-4),.22)
def rough_lead(s,tip,end,val):
    x,y=end;b=(x+30,y) if tip[0]>x else (x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0130','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def right(p):return (500+2*p[0],220-2*p[1])
def D(p):return (250+5*(p[0]-23),385-5*p[1])
def E(p):return (350+5*(p[0]-27),385-5*(p[1]-26))
def removed(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in g['section']:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def view_arrow(s,tail,tip,legacy=False):
    dx,dy=tip[0]-tail[0],tip[1]-tail[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    s.line(tail,tip,.22)
    if legacy:s.arrow(*tip,ux,uy);return
    head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
    s.poly([tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)],fill=1)
def detail(s,g,fn,box,mutation=None):
    xl,yb=fn((box[0],box[2]));xr,yt=fn((box[1],box[3]))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='detail_missing':hatching(s,g,fn);outline(s,g['full'],fn)
    s.c.restoreState()
    # Only freehand crop boundaries intersecting real material, no invented manufactured contour.
    if fn==D:
        # Flat bottom at the left truncation, cylindrical wall at the upper truncation.
        pts=[(xl,fn((23,0))[1]),(xl-.6,382),(xl+.6,379),(xl,fn((23,2))[1])]
        for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
        pts=[(fn((28,8))[0],yt),(fn((29,8))[0],yt+.6),(fn((30,8))[0],yt)]
        for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
    else:
        # Cylindrical wall at bottom, flange at right.
        pts=[(fn((28,26))[0],yb),(fn((29,26))[0],yb-.6),(fn((30,26))[0],yb)]
        for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
        pts=[(xr,fn((34,30))[1]),(xr-.6,fn((34,31))[1]),(xr,fn((34,32))[1])]
        for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
def radial(s,c,r,angle,off,end,t,mutation=None):
    a=math.radians(angle);dx,dy=math.cos(a),-math.sin(a);tip=(c[0]+r*dx,c[1]+r*dy);bend=(c[0]+off*dx,c[1]+off*dy)
    if mutation=='bad_radius_arrow':bend=(bend[0]+3,bend[1])
    s.leader(tip,bend,(end,bend[1]),t)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0130 - Чашка вытяжная')
    solid=cq.importers.importStep(str(step)).val();f,t,r,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    if mutation!='missing_right':outline(s,r,right)
    cut(s,a,A,mutation=='no_A_hatch');removed(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(280,35,'А-А',label);s.text(320,165,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);s.text(500,145,'В',label)
    s.text(270,333,'Г',label);s.text(283,333,'(5:1)',3.5);s.text(367,333,'Д',label);s.text(380,333,'(5:1)',3.5)
    X=lambda x:125+2*x;Z=lambda z:100-2*z;T=lambda y:230-2*y
    s.center((125,31),(125,106),anchors=[(125,68)])
    s.vd(27,Z(32),Z(0),X(-42),X(-24),'32±0,1')
    s.hd(X(-30),X(30),115,Z(6),Z(6),'⌀60±0,1' if mutation!='wrong_diameter' else '⌀61±0,1')
    # Right normal view displaced, arrow points left.
    view_arrow(s,(222,115),(207,115),mutation=='small_view_arrow');s.text(228,109,'В',label)
    # Horizontal transverse cut through side opening.
    for xx in (31,210):mark(s,xx,Z(15),'Б',1 if mutation!='reverse_B' else -1,True,label)
    # Main plan geometry: actual cut chord and open flange notch.
    s.center((36,230),(202,230),anchors=[(125,230)]);s.center((125,141),(125,319),anchors=[(125,230)])
    for xx in (33,230):mark(s,xx,230,'А',1 if mutation=='reverse_A' else -1,True,label)
    s.hd(125,X(36),132,141,T(math.sqrt(42**2-36**2)),'36±0,1' if mutation!='wrong_chord' else '37±0,1')
    s.hd(X(-5),X(5),168,T(36),T(36),'10±0,1' if mutation!='wrong_notch_width' else '11±0,1')
    s.vd(216,T(36),T(0),X(5),X(36),'36±0,1' if mutation!='wrong_notch_root' else '35±0,1')
    radial(s,top((0,0)),84,-135,104,30,'R42±0,2' if mutation!='wrong_flange_r' else 'R43±0,2')
    # Actual side slot dimensions in the displaced normal view.
    s.center((500,151),(500,225),anchors=[(500,190)])
    s.hd(494,506,171,184,184,'6±0,1' if mutation!='wrong_slot_width' else '7±0,1')
    s.vd(525,184,196,506,506,'6±0,1' if mutation!='wrong_slot_height' else '7±0,1')
    s.vd(540,196,220,506,548,'12±0,1' if mutation!='wrong_slot_z' else '13±0,1')
    # Reference inner diameter (derived from outer diameter and uniform thickness).
    s.center((365,50),(365,126),anchors=[(365,90)])
    s.hd(309,421,39,64,64,'⌀56*' if mutation!='wrong_ref_d' else '⌀55*')
    # Cross section through side slot, opposite wall preserved.
    s.center((255,235),(385,235),anchors=[(320,235)]);s.center((320,170),(320,300),anchors=[(320,235)])
    # Two source selection circles and enlarged actual meridian portions.
    for center,rad,angle,bend,end,letter in [(A((27,3)),14,45,(439,134),(455,134),'Г'),(A((30.5,30)),13,-45,(450,38),(466,38),'Д')]:
        cx,cy=center;s.circle(cx,cy,rad,.22);q=math.radians(angle);tip=(cx+rad*math.cos(q),cy+rad*math.sin(q));s.leader(tip,bend,end,letter,label,False)
    detail(s,a,D,(23,31,-1,8),mutation)
    detail(s,a,E,(27,34,26,33),mutation)
    # Thickness at the physically flat bottom, shared by entire explicitly uniform wall.
    s.vd(228,D((23,2))[1],D((23,0))[1],D((23,2))[0],D((23,0))[0],'2±0,1' if mutation!='wrong_thickness' else '3±0,1')
    radial(s,D((24,6)),20,-45,-10,230,'R4±0,2' if mutation!='wrong_bottom_r' else 'R5±0,2',mutation)
    radial(s,D((24,6)),30,-45,48,307,'R6*' if mutation!='wrong_ref_bottom' else 'R7*')
    radial(s,E((32,28)),10,135,-12,400,'R2±0,2' if mutation!='wrong_top_r' else 'R3±0,2')
    radial(s,E((32,28)),20,135,36,331,'R4*' if mutation!='wrong_ref_top' else 'R5*')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Толщина постоянная по профилю; см. Г.'),(334,'3. Размеры со * справочные.'),(340,'4. Вырез симметричен X=0; прорезь — Y=0.'),(346,'5. Внутренняя цилиндрическая стенка: Ra 3,2.'),(352,'6. Заусенцы удалить. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Чашка вытяжная',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0130.step',ROOT/'SPURV-0130.pdf')
