"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (65+2*p[0],100-2*p[1])
def top(p):return (65+2*p[0],210-2*p[1])
def A(p):return (400+5*p[0],108-5*p[1])
def B(p):return (410+2*p[0],240-2*p[1])
def E(p):return (330+5*(p[0]-67),310-5*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0156','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def general_ra(s,mutation=None):
    k=1 if mutation=='wrong_general_ra_scale' else 1.5
    w=.22 if mutation=='wrong_general_ra_width' else .22*k
    x,y=519,20
    def p(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8)),((4.5,7.8),(24,7.8))]:s.line(p(*a),p(*b),w)
    s.text(x+5*k,y-2.7*k,'Ra 6,3',3.5*k,False)
    s.text(563,17,'(',4.5);s.text(581,17,')',4.5)
    k=1.5 if mutation=='wrong_bracket_ra_scale' else 1
    x,y=570,20
    def q(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8))]:s.line(q(*a),q(*b),.22*k)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0156 - Вал трёхлепестковый')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(400,22,'А-А',label);s.text(423,22,'(5:1)',3.5);s.text(410,202,'Б-Б',label)
    X=lambda x:65+2*x;Z=lambda z:100-2*z;T=lambda y:210-2*y
    s.hd(X(0),X(28),37,Z(8+7*math.sqrt(3)/2),Z(8+7*math.sqrt(3)/2),'28±0,1' if mutation!='wrong_lobe_length' else '29±0,1')
    s.hd(X(28),X(65),37,Z(12),Z(12),'37±0,1' if mutation!='wrong_round_length' else '38±0,1')
    s.hd(X(69),X(90),37,Z(11),Z(10),'21±0,1' if mutation!='wrong_end_length' else '22±0,1')
    s.hd(X(0),X(90),150,Z(-8-7*math.sqrt(3)/2),Z(-10),'90*')
    s.center((59,100),(166,100));s.center((178,100),(251,100))
    s.center((59,210),(251,210),anchors=[(157,210)])
    s.vd(174,Z(12),Z(-12),174,174,'⌀24±0,05' if mutation!='wrong_round_d' else '⌀25±0,05')
    s.vd(263,Z(11),Z(-11),X(89),X(89),'⌀22±0,1' if mutation!='wrong_end_d' else '⌀23±0,1')
    s.leader(front((89.5,10.5)),(271,60),(300,60),'1×45°' if mutation!='wrong_chamfer' else '0,5×45°')
    for yy in (62,138):mark(s,X(14),yy,'А',1 if mutation=='reverse_A' else -1,False,label)
    for yy in (70,130):mark(s,X(46),yy,'Б',1,False,label)
    # Through mounting hole, independent location and diameter; axis Z normal to plan.
    s.center((157,199),(157,221),anchors=[(157,210)])
    s.leader(top((46+2.5/math.sqrt(2),2.5/math.sqrt(2))),(177,194),(196,194),'⌀5±0,1' if mutation!='wrong_hole_d' else '⌀6±0,1')
    s.hd(X(0),X(46),264,T(-11.5),T(-2.5),'46±0,1' if mutation!='wrong_hole_x' else '47±0,1')
    rough_lead(s,top((45,12)),(185,167),'1,6')
    # The true lobed section is formed by 3 convex and 3 concave tangent circular faces.
    s.center((336,108),(482,108),anchors=[(400,108)])
    s.center((400,31),(400,185),anchors=[(400,108)])
    for deg in (0,120,240):
        u=math.radians(deg);x,y=A((7*math.cos(u),7*math.sin(u)))
        s.center((x-5,y),(x+5,y),anchors=[(x,y)]);s.center((x,y-5),(x,y+5),anchors=[(x,y)])
    q=math.radians(35);p=(7+8*math.cos(q),8*math.sin(q));r=(7+12*math.cos(q),12*math.sin(q))
    s.leader(A(p),A(r),(555,A(r)[1]),'3 дуги R8±0,1' if mutation!='wrong_lobe_r' else '3 дуги R9±0,1')
    b0=7/2+math.sqrt(121-3*7**2/4);u=math.pi/3;tip=A(((b0-3)*math.cos(u),(b0-3)*math.sin(u)));bend=A(((b0+2)*math.cos(u),(b0+2)*math.sin(u)))
    s.leader(tip,bend,(555,bend[1]),'3 дуги R3±0,1' if mutation!='wrong_valley_r' else '3 дуги R4±0,1')
    q=math.radians(-35);rough_lead(s,A((7+8*math.cos(q),8*math.sin(q))),(497,142),'1,6' if mutation!='wrong_convex_ra' else '3,2')
    tip=A((-(b0-3),0));bend=(330,121);end=(300,121);s.line(tip,bend,.22);s.line(bend,end,.22);dd=(tip[0]-bend[0],tip[1]-bend[1]);mm=math.hypot(*dd);s.arrow(*tip,dd[0]/mm,dd[1]/mm);rough(s,*end,'3,2' if mutation!='wrong_concave_ra' else '1,6')
    # Coordinates of actual convex centers in section; concave centers derived by tangency.
    s.text(494,195,'Центры выпуклых дуг',3.5,False)
    cols=[497,519,552,585];ys=[200,211,222,233,244]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Центр','L±0,1','Угол±1°'),('1','7' if mutation!='wrong_center' else '8','0'),('2','7','120'),('3','7','240' if mutation!='wrong_phase' else '250')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(497,251,'L от оси; углы от +Y',3.3,False);s.text(497,257,'против часовой стрелки.',3.3,False)
    # Independent section of the real mounting bore, viewing from -X.
    s.center((381,240),(439,240),anchors=[(410,240)])
    s.center((410,211),(410,269),anchors=[(410,240)])
    # Local groove enlargement, both diameters physically present, no invented geometry.
    s.circle(*front((67,0)),23,.22);s.line(front((67,-11.5)),(210,139),.22);s.text(217,139,'В',label)
    s.text(300,238,'В',label);s.text(313,238,'(5:1)',3.5)
    xl,yt=E((60,15));xr,yb=E((74,-15))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='missing_detail':outline(s,f,E)
    s.c.restoreState()
    for x,z in [(xl,12),(xr,11)]:
        s.line((x,E((0,z))[1]),(x-.5,310-15),.22);s.line((x-.5,310-15),(x+.5,310+15),.22);s.line((x+.5,310+15),(x,E((0,-z))[1]),.22)
    s.hd(E((65,0))[0],E((69,0))[0],245,E((65,12))[1],E((69,11))[1],'4±0,1' if mutation!='wrong_groove_length' else '5±0,1')
    s.center((xl-5,310),(322,310));s.center((334,310),(xr+5,310))
    s.vd(330,E((0,10))[1],E((0,-10))[1],330,330,'⌀20±0,1' if mutation!='wrong_groove_d' else '⌀21±0,1')
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,298,'Технические требования',3.3,False)
    for y,txt in [(304,'1. Неуказанные предельные отклонения:'),(310,'   линейных ±0,2 мм, углов ±1°.'),(316,'2. 3 вогнутые дуги касательны к выпуклым.'),(322,'   Центры вогнутых дуг на биссектрисах.'),(328,'3. Ra 1,6 на выпуклых, Ra 3,2 на вогнутых.'),(334,'4. +Y вправо на А-А; ось отверстия ⌀5'),(340,'   перпендикулярна направлению центра 1.'),(346,'5. * Размер для справок. Заусенцы удалить.'),(352,'6. Профиль авторский. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Вал трёхлепестковый',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0156.step',ROOT/'SPURV-0156.pdf')
