"""One A2 civil sheet cover: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (50+2*p[0],110-2*p[1])
def top(p):return (50+2*p[0],250-2*p[1])
def A(p):return (320+2*p[0],110-2*p[1])
def B(p):return (480+2*p[0],270-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0115','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def D(p):return (575+2*p[0],205-2*p[1])
def view_arrow(s,tail,tip,legacy=False):
    dx,dy=tip[0]-tail[0],tip[1]-tail[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    s.line(tail,tip,.22)
    if legacy:s.arrow(*tip,ux,uy);return
    head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
    s.poly([tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)],fill=1)
def radial(s,c,r,angle,offset,end,t,mutation=None):
    a=math.radians(angle);dx,dy=math.cos(a),-math.sin(a);tip=(c[0]+r*dx,c[1]+r*dy);bend=(c[0]-offset*dx,c[1]-offset*dy)
    if mutation=='bad_radius_arrow':bend=(bend[0]+3,bend[1])
    s.leader(tip,bend,(end,bend[1]),t)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0115 - Крышка листовая')
    solid=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    if mutation!='missing_D':outline(s,d,D)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(400,38,'А-А',label);s.text(400,195,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);s.text(515,135,'В',label)
    X=lambda x:50+2*x;Z=lambda z:110-2*z;T=lambda y:250-2*y
    # Straight lengths are tangent-to-tangent, not fictitious flat pattern lengths.
    s.hd(X(0),X(40),121,Z(-1),Z(-1),'40±0,1')
    s.hd(X(49),X(75),34,Z(30),Z(30),'26±0,1' if mutation!='wrong_flat3' else '25±0,1')
    s.vd(222,Z(26),Z(12),X(79),X(79),'14±0,1' if mutation!='wrong_flat4' else '13±0,1')
    # Thickness at the physical free edge, small dimension with outward arrow stems.
    s.line((X(0),Z(1)),(31,Z(1)),.22);s.line((X(0),Z(-1)),(31,Z(-1)),.22)
    s.line((33,103),(33,117),.22);s.arrow(33,Z(1),0,1);s.arrow(33,Z(-1),0,-1)
    s.dtext(31.2,123,'2±0,1' if mutation!='wrong_thickness' else '3±0,1',True)
    # Inner radii at exact circular edge points. The radial line is collinear with the measured arc center.
    radial(s,front((40,4)),6,-45,15,104,'R3±0,2' if mutation!='wrong_r1' else 'R4±0,2',mutation)
    radial(s,front((49,24)),8,135,12,174,'R4±0,2' if mutation!='wrong_r2' else 'R3±0,2')
    radial(s,front((75,26)),4,45,18,177,'R2±0,2' if mutation!='wrong_r3' else 'R3±0,2')
    # Displaced view from the left (actual horizontal projection).
    view_arrow(s,(29,72),(44,72),mutation=='small_view_arrow');s.text(34,65,'В',label)
    # Plan source mark: opposing true sections at the two independent hole locations.
    for xx in (43,216):
        mark(s,xx,T(18),'А',1 if mutation=='reverse_A' else -1,True,label)
        mark(s,xx,T(42),'Б',1,True,label)
    # Base width and hole center dimensions on actual top plan.
    s.vd(27,T(60),T(0),X(0),X(0),'60±0,2')
    cx,cy=top((17,18));s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)]);s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)])
    s.hd(X(0),cx,265,T(0),cy,'17±0,1' if mutation!='wrong_hole1_x' else '18±0,1')
    s.vd(63,cy,T(0),cx,63,'18±0,1')
    s.leader((cx+8/math.sqrt(2),cy-8/math.sqrt(2)),(106,195),(126,195),'1: ⌀8+0,15' if mutation!='wrong_hole1_d' else '1: ⌀9+0,15')
    # First vertical panel hole in the displaced left view: y42 from front, z14 from lower outside face z=-1.
    cx,cy=D((-42,14));s.center((cx-10,cy),(cx+10,cy),anchors=[(cx,cy)]);s.center((cx,cy-10),(cx,cy+10),anchors=[(cx,cy)])
    s.hd(cx,575,221,cy,207,'42±0,1' if mutation!='wrong_hole2_y' else '41±0,1')
    s.vd(582,cy,207,cx,575,'15±0,1' if mutation!='wrong_hole2_z' else '14±0,1')
    s.leader((cx-6/math.sqrt(2),cy-6/math.sqrt(2)),(476,155),(458,155),'2: ⌀6+0,15' if mutation!='wrong_hole2_d' else '2: ⌀7+0,15')
    # Second straight panel's true tangent-to-tangent length in the axial cut; no duplicate.
    xa=lambda x:320+2*x;za=lambda z:110-2*z
    s.vd(390,za(24),za(4),xa(43),xa(43),'20±0,1' if mutation!='wrong_flat2' else '21±0,1')
    # IDs (not diameters repeated) for through holes in cuts. Hatch is based on actual clipped BRep.
    s.leader(A((21,1)),(372,91),(388,91),'1')
    s.leader(B((-43,17)),(375,225),(361,225),'2')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Все три угла гиба 90° ±1°.'),(334,'3. Размеры полок от точек касания гибов.'),(340,'4. Стенки отверстий: Ra 3,2.'),(346,'5. Заусенцы удалить. Развёртка не задана.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Крышка листовая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0115.step',ROOT/'SPURV-0115.pdf')
