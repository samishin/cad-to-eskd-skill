"""One A2 civil fixture support: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (54+2*p[0],103-2*p[1])
def top(p):return (54+2*p[0],242-2*p[1])
def A(p):return (349+2*p[0],111-2*p[1])
def B(p):return (514+2*p[0],111-2*p[1])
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
    x,y=end;b=(x+30,y) if tip[0]>x and end!=(94,48) else (x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0104','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def C(p):return (329+2*p[0],246-2*p[1])
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0104 - Вал опорный')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch');cut(s,c,C,mutation=='no_C_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(349,42,'А-А',label);s.text(514,42,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);s.text(435,185,'В-В',label)
    X=lambda x:54+2*x;Z=lambda z:103-2*z;T=lambda y:242-2*y
    s.center((48,103),(172,103),anchors=[(118,103)]);s.center((180,103),(245,103),anchors=[(226,103)]);s.center((253,103),(272,103))
    s.center((48,242),(272,242),anchors=[(118,242)])
    s.center((297,111),(401,111),anchors=[(349,111)])
    s.center((349,59),(349,163),anchors=[(349,111)])
    s.center((462,111),(566,111),anchors=[(514,111)])
    s.center((514,59),(514,163),anchors=[(514,111)])
    s.center((323,246),(547,246),anchors=[(391,246),(501,246)])
    # Exterior diameters and independent axial stations.
    s.hd(X(0),X(106),25,Z(20),Z(17),'106±0,2')
    s.hd(X(0),X(32),39,Z(20),Z(24),'32±0,1')
    s.hd(X(32),X(62),39,Z(24),Z(24),'30±0,1' if mutation!='wrong_shoulder' else '31±0,1')
    s.vd(38,Z(20),Z(-20),X(0),X(0),'⌀40h6',dev(0,-.025 if mutation=='wrong_fit1' else -.016,True))
    s.vd(280,Z(17),Z(-17),X(106),X(106),'⌀34h7',dev(0,-.016 if mutation=='wrong_fit2' else -.025,True))
    s.line((149,T(24)),(149,T(-24)),.22);s.arrow(149,T(24),0,-1);s.arrow(149,T(-24),0,1);s.dtext(147.2,229,'⌀48±0,1',True)
    # A and B true transverse cuts and C longitudinal plane at Z=4.
    for yy in (57,149):
        mark(s,X(16),yy,'А',-1 if mutation=='reverse_A' else 1,False,label)
    for yy in (202,282):mark(s,X(86),yy,'Б',-1,False,label)
    for xx in (45,291):mark(s,xx,Z(4),'В',1,True,label)
    # First flat: longitudinal bounds and floor from lower cylindrical tangent.
    s.hd(X(0),X(4),304,T(-20),T(-12),'4±0,1',short=True)
    s.hd(X(4),X(28),319,T(-12),T(-12),'24±0,1' if mutation!='wrong_flat1_length' else '25±0,1')
    s.vd(414,A((0,16))[1],A((0,-20))[1],A((12,16))[0],A((0,-20))[0],'36±0,05' if mutation!='wrong_flat1_floor' else '35±0,05')
    rough_lead(s,A((0,16)),(387,53),'3,2' if mutation!='wrong_flat1_ra' else '1,6')
    # Datum from first diameter and parallelism on its flat.
    # Triangle attached to left diameter extension beyond the line (not a projected material edge).
    s.datum(47,63,'А')
    fx,fy=302,45
    s.rect(fx,fy,fx+29,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24);s.line((fx+22,fy),(fx+22,fy+7),.24)
    s.line((fx+1.6,fy+5.8),(fx+4.8,fy+1.2),.24);s.line((fx+3.4,fy+5.8),(fx+6.6,fy+1.2),.24)
    s.text(fx+14.5,fy+5.35,'0,05',3.3);s.text(fx+25.5,fy+5.35,'А',3.3)
    # attach to flat at x16, z16 via section upper face without crossing dimension text
    tip=A((-5,16));bend=(337,48.5);s.line((fx+29,fy+3.5),bend,.22);s.line(bend,tip,.22);dd=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*dd);s.arrow(*tip,dd[0]/m,dd[1]/m)
    # Second flat bounds on plan and offset from the axial plane on its cross section.
    s.hd(X(62),X(68),307,T(-17),T(-13),'6±0,1',short=True)
    s.hd(X(68),X(102),319,T(-13),T(-13),'34±0,1')
    s.hd(B((-13,0))[0],514,166,B((-13,0))[1],111,'13±0,05' if mutation!='wrong_flat2_floor' else '12±0,05')
    rough_lead(s,B((-13,-7)),(430,143),'1,6' if mutation!='wrong_flat2_ra' else '3,2')
    rough_lead(s,front((30,20)),(94,48),'0,8')
    rough_lead(s,front((104,-17)),(286,174),'1,6')
    # Side pocket, centered on axial plane, from front and C actual cut.
    s.hd(X(32),X(39),159,Z(-24),Z(-5),'7±0,1',short=True)
    s.hd(X(39),X(55),176,Z(-5),Z(-5),'16±0,1' if mutation!='wrong_pocket_length' else '15±0,1')
    s.vd(179,Z(5),Z(-5),X(55),X(55),'10±0,1')
    s.c.saveState();s.c.setFillColorRGB(1,1,1);s.c.rect(*s.p(433,278),7*U,24*U,stroke=0,fill=1);s.c.restoreState();s.vd(440,246,C((47,-19))[1],440,C((47,-19))[0],'19±0,1' if mutation!='wrong_pocket_floor' else '18±0,1')
    rough_lead(s,C((46,-19)),(395,306),'3,2')
    # Blind hole is dimensioned in front and cut at its real center-height.
    hx,hy=front((86,4));s.center((hx-10,hy),(hx+10,hy),anchors=[(hx,hy)]);s.center((hx,hy-10),(hx,hy+10),anchors=[(hx,hy)])
    s.leader((hx+6/math.sqrt(2),hy-6/math.sqrt(2)),(241,63),(266,63),'⌀6+0,1' if mutation!='wrong_hole_diameter' else '⌀7+0,1')
    s.hd(X(62),X(86),187,Z(-24),hy,'24±0,1' if mutation!='wrong_hole_x' else '23±0,1')
    # height from centerline, dimension on front at right between the real levels.
    s.vd(252,hy,Z(0),hx,252,'4±0,1')
    # actual blind depth on the cut in the normal direction from entry plane.
    s.vd(564,C((86,-5))[1],C((86,-13))[1],C((89,-5))[0],C((89,-13))[0],'8±0,1' if mutation!='wrong_depth' else '9±0,1')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Выборка симметрична относительно осевой плоскости.'),(334,'3. Отверстие ⌀6 глухое, дно плоское.'),(340,'4. Лыски расположены под углом 90° друг к другу.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Вал опорный',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0104.step',ROOT/'SPURV-0104.pdf')
