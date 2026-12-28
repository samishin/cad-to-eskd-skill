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
def top(p):return (54+2*p[0],216-2*p[1])
def A(p):return (329+2*p[0],110-2*p[1])
def B(p):return (332+2*p[0],244-2*p[1])
def C(p):return (468+2*p[0],244-2*p[1])
def D(p):return (125+5*p[0],340-5*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0138','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0138 - Шпиндель с гнездом')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for name,g,fn in [('A',a,A),('B',b,B),('C',c,C)]:cut(s,g,fn,mutation=='no_'+name+'_hatch')
    path=s.c.beginPath();path.circle(*s.p(125,340),73.75*U);s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
    if mutation!='no_D_hatch':hatching(s,b,D)
    s.c.restoreState()
    s.arc(125,340,73.75,0,360,.22)
    # Detail from the actual section boundary only, not a second invented contour.
    for loop in closed_loops(b['section']):
        if max(math.hypot(*p) for p in loop)<16:
            for p,q in zip(loop,loop[1:]):s.line(D(p),D(q),.6)
    label=5 if mutation=='small_labels' else 7
    s.text(429,38,'А-А',label);s.text(332,190,'Б-Б',label);s.text(468,190,'В-В',label);s.text(245,299,'Г',label);s.text(257,299,'(5:1)' if mutation!='wrong_detail_scale' else '(2:1)',3.5)
    X=lambda x:54+2*x;Z=lambda z:110-2*z;T=lambda y:216-2*y
    s.center((48,110),(260,110),anchors=[(102,110)])
    s.center((48,216),(174,216),anchors=[(140,216)]);s.center((184,216),(260,216),anchors=[(218,216)])
    s.center((323,110),(441,110),anchors=[(385,110)]);s.center((451,110),(535,110))
    for fn,r in ((B,24),(C,17)):
        x,y=fn((0,0));s.center((x-2*r-5,y),(x+2*r+5,y),anchors=[(x,y)]);s.center((x,y-2*r-5),(x,y+2*r+5),anchors=[(x,y)])
    s.center((48,340),(202,340),anchors=[(125,340)]);s.center((125,263),(125,414),anchors=[(125,340)])
    s.hd(X(0),X(100),28,Z(24),Z(15),'100±0,2')
    s.hd(X(0),X(28),45,Z(24),Z(24),'28±0,1')
    s.hd(X(28),X(66),45,Z(20),Z(20),'38±0,1' if mutation!='wrong_station' else '39±0,1')
    s.vd(38,Z(24),Z(-24),X(0),X(0),'⌀48±0,1')
    s.vd(273,Z(15),Z(-17),X(100),X(100),'32±0,1' if mutation=='wrong_flat' else '32±0,05')
    s.vd(182,T(20),T(-20),182,182,'⌀40±0,05')
    s.vd(273,T(17),T(-17),X(100),X(100),'⌀34±0,1')
    for xx in (45,262):mark(s,xx,T(0),'А',1 if mutation=='reverse_A' else -1,True,label)
    for yy in (57,165):mark(s,X(12),yy,'Б',-1,False,label)
    for yy in (68,153):mark(s,X(85),yy,'В',-1,False,label)
    s.hd(X(78),X(100),277,T(-8),T(-8),'22±0,1' if mutation!='wrong_flat_length' else '23±0,1')
    xa=lambda x:329+2*x;za=lambda z:110-2*z
    s.hd(xa(0),xa(22),166,za(-12),za(-12),'22±0,1' if mutation!='wrong_socket_depth' else '21±0,1')
    s.hd(xa(70),xa(100),166,za(-10),za(-10),'30±0,1' if mutation!='wrong_bore_depth' else '31±0,1')
    s.vd(449,za(6),za(-6),449,449,'⌀12±0,1' if mutation!='wrong_channel' else '⌀13±0,1')
    s.vd(554,za(10),za(-10),xa(100),xa(100),'⌀20±0,05' if mutation!='wrong_counterbore' else '⌀21±0,05')
    # Mark detail from real cross section, enclosed region by thin circle.
    s.arc(332,244,29.5,0,360,.22);s.line((352.86,223.14),(388,207),.22);s.text(394,204,'Г',label)
    s.vd(214,D((0,12))[1],D((0,-12))[1],D((24/math.sqrt(3)/2,12))[0],D((24/math.sqrt(3)/2,-12))[0],'24±0,05' if mutation!='wrong_AF' else '25±0,05')
    rough_lead(s,D((-24/math.sqrt(3)*.75,-6)),(44,400),'3,2' if mutation!='wrong_socket_ra' else '6,3')
    rough_lead(s,front((52,20)),(163,62),'1,6' if mutation!='wrong_journal_ra' else '3,2')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,305,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. Гнездо: правильный шестиугольник.'),(328,'3. Две грани гнезда параллельны лыске.'),(334,'4. Гнездо сообщается с каналом ⌀12.'),(340,'5. Все шесть граней гнезда: Ra 3,2.'),(346,'6. Заусенцы удалить.'),(352,'7. Не для производства.')]:
        if mutation=='wrong_phase_note' and y==328:txt='3. Грани гнезда повернуты на 15°.'
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Шпиндель с гнездом',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0138.step',ROOT/'SPURV-0138.pdf')
