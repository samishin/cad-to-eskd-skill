"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (54+2*p[0],110-2*p[1])
def top(p):return (54+2*p[0],238-2*p[1])
def A(p):return (329+2*p[0],110-2*p[1])
def B(p):return (386+2*p[0],257-2*p[1])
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
    x,y=end;b=(x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0101','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def local_vd(s,x,a,b,xa,xb,t,dev=None,*,label_y,extend=None):
    # Preserve witnessed endpoints and arrows; only position the dimension number
    # off the centerline or beyond the short interval (ГОСТ 2.307-2011 5.24,5.30,5.31).
    for y,q in [(a,xa),(b,xb)]:s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a),(x,b),.22);s.arrow(x,a,0,-1);s.arrow(x,b,0,1)
    if extend is not None:s.line((x,b),(x,extend),.22)
    s.dtext(x-1.8,label_y,t,True,dev)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0101 - Шпиндель полый')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(429,38,'А-А',label);s.text(386,198,'А-А' if mutation=='wrong_caption' else 'Б-Б',label)
    X=lambda x:54+2*x;Z=lambda z:110-2*z;T=lambda y:238-2*y
    s.center((48,110),(260,110),anchors=[(102,110)])
    s.center((48,238),(260,238),anchors=[(140,238),(218,238)])
    s.center((323,110),(535,110),anchors=[(385,110)])
    s.center((334,257),(438,257),anchors=[(386,257)])
    s.center((386,205),(386,309),anchors=[(386,257)])
    s.hd(X(0),X(100),28,Z(24),Z(17),'100±0,2')
    s.hd(X(0),X(24),45,Z(24),Z(24),'24±0,1')
    s.hd(X(24),X(65),45,Z(20),Z(20),'41±0,1' if mutation!='wrong_shoulder' else '40±0,1')
    s.vd(38,Z(24),Z(-24),X(0),X(0),'⌀48±0,1')
    s.vd(273,Z(17),Z(-17),X(100),X(100),'⌀34±0,1')
    # Fit diameter dimension across middle cylindrical section in top view.
    fitdev=dev(0,-.025 if mutation=='wrong_fit' else -.016,True)
    if mutation in ('old_40_text','old_all_text_collisions'):s.vd(182,T(20),T(-20),182,182,'⌀40h6',fitdev)
    else:local_vd(s,182,T(20),T(-20),182,182,'⌀40h6',fitdev,label_y=253)
    # Cut marks on the actual views, projected as viewing arrows.
    for xx in (45,286):mark(s,xx,T(0),'А',1 if mutation=='reverse_A' else -1,True,label)
    for yy in (65,155):mark(s,X(82),yy,'Б',-1,False,label)
    # Radial channel and keyway in actual plan view.
    s.center((140,227),(140,249),anchors=[(140,238)])
    s.leader((140+5/math.sqrt(2),238-5/math.sqrt(2)),(153,205),(171,205),'⌀5+0,1' if mutation!='wrong_channel' else '⌀6+0,1')
    s.hd(X(0),X(43),177,T(24),T(0),'43±0,1')
    s.hd(X(65),X(70),297,T(-17),T(-3),'5±0,1',short=True)
    s.hd(X(70),X(94),309,T(-3),T(-3),'24±0,1' if mutation!='wrong_slot_length' else '23±0,1')
    if mutation in ('old_6_text','old_all_text_collisions'):s.vd(268,T(3),T(-3),X(91),X(91),'6±0,05')
    else:local_vd(s,268,T(3),T(-3),X(91),X(91),'6±0,05',label_y=252,extend=260)
    # Semicircular rounded ends are defined by width and the shape note; radius R3 is not a redundant independent dimension.
    s.text(48,323,'Паз симметричен относительно осевой плоскости отверстия ⌀5.',3.5,False)
    s.text(48,331,'Полукруглые концы паза; дно плоское.',3.5,False)
    # Axial section: cone endpoints, axial depth and stepped bore.
    xa=lambda x:329+2*x;za=lambda z:110-2*z
    s.vd(314,za(15),za(-15),xa(0),xa(0),'⌀30±0,05')
    if mutation in ('old_20_text','old_all_text_collisions'):s.vd(xa(31),za(10),za(-10),xa(31),xa(31),'⌀20±0,05')
    else:local_vd(s,xa(31),za(10),za(-10),xa(31),xa(31),'⌀20±0,05',label_y=120)
    s.vd(554,za(7),za(-7),xa(100),xa(100),'⌀14H7',dev(.027 if mutation=='wrong_bore' else .018,0,True))
    s.hd(xa(0),xa(28),166,za(-15),za(-10),'28±0,1' if mutation!='wrong_cone_length' else '29±0,1')
    s.hd(xa(0),xa(52),178,za(-15),za(-7),'52±0,1')
    # Cone roughness leader tip at true linear cone profile, radius 15-5x/28.
    z=15-5*12/28;rough_lead(s,A((12,z)),(365,57),'1,6' if mutation!='wrong_cone_ra' else '3,2')
    # Middle locating diameter Ra and cylindricity, actual exterior at x54.
    rough_lead(s,front((52,20)),(163,62),'0,8' if mutation!='wrong_seat_ra' else '1,6')
    # Datum A applies to explicitly dimensioned axis of the locating cylinder; attach to the same diameter dimension extension.
    if mutation=='old_axis_datum':
        s.datum(192,278,'А')
        s.line((182,278),(192,278),.22)
    else:
        # ГОСТ Р 2.308-2023 §6.6 Fig.25: actual diameter-line continuation,
        # base across its axis and apex towards frame; no offset to a surface.
        s.line((182,198),(182,192),.22)
        s.poly([(180.3,192),(183.7,192),(182,188.9)],fill=1)
        s.line((182,188.9),(182,184),.22)
        s.rect(178,177,186,184,.24);s.text(182,182.5,'А',3.5)
    fx,fy=112,157
    s.rect(fx,fy,fx+22,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24)
    s.arc(fx+3.5,fy+3.5,1.25,0,360,.22);s.line((fx+.7,fy+4.9),(fx+3.3,fy+.6),.22);s.line((fx+3.7,fy+6.4),(fx+6.3,fy+2.1),.22)
    s.text(fx+14.5,fy+5.35,'0,02',3.3)
    tip,bend=front((38,-20)),(141,160.5)
    s.line((fx+22,fy+3.5),bend,.22);s.line(bend,tip,.22);dd=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*dd);s.arrow(*tip,dd[0]/m,dd[1]/m)
    # Transverse section through keyway, diameter 34 and floor distance from opposite tangent.
    s.vd(468,B((0,14))[1],B((0,-17))[1],B((3,14))[0],B((0,-17))[0],'31±0,05' if mutation!='wrong_floor' else '30±0,05')
    rough_lead(s,B((0,14)),(460,213),'3,2' if mutation!='wrong_floor_ra' else '6,3')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Отверстие ⌀5 сообщается с расточкой.'),(334,'3. Поверхность ⌀14H7: Ra 1,6.'),(340,'4. Заусенцы удалить.'),(346,'5. Конус авторский; без стандартной посадки.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Шпиндель полый',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0101.step',ROOT/'SPURV-0101.pdf')
