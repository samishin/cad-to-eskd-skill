"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (190+2*p[0],110-2*p[1])
def top(p):return (190+2*p[0],220-2*p[1])
def Right(p):return (108+2*p[0],110-2*p[1])
def A(p):return (445+5*p[0],110-5*p[1])
def D(p):return (116+10*(p[0]-11.5),340-10*(p[1]-8.5))
def E(p):return (350+5*(p[0]-29.5),237-5*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0146','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def side_thread(s,fn,scale,mutation=None,limit=None):
    gap=1.2 if mutation!='wrong_thread_gap' else 2.2
    r=6-gap/scale
    xend=61-r
    if limit is not None:xend=min(xend,limit)
    if mutation!='missing_thread_lines':
        for zz in (-r,r):s.line(fn((31,zz)),fn((55 if mutation=='short_thread_line' and limit is None else xend,zz)),.22)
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
    s=S(pdf);s.c.setTitle('СПУРВ.0146 - Болт с фасонной головкой')
    solid=cq.importers.importStep(str(step)).val();f,t,right,a=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    # Ordinary end chamfer is not drawn in the perpendicular thread view: suppress its
    # actual small end circle, but retain the major and all unrelated contours.
    for row in right['sharp']+right['silhouette']:
        if max(abs(math.hypot(*p)-5) for p in row)<.005 and mutation!='show_chamfer_circle':continue
        for p,q in zip(row,row[1:]):s.line(Right(p),Right(q),.6)
    if mutation!='no_thread_arc':s.arc(108,110,12-1.2,35,360 if mutation=='full_thread_arc' else 270,.22)
    if mutation!='no_A_hatch':cut(s,a,A)
    else:outline(s,a['full'],A)
    label=5 if mutation=='small_labels' else 7
    s.text(408,47,'А-А',label);s.text(431,47,'(5:1)',3.5)
    X=lambda x:190+2*x;Z=lambda z:110-2*z;T=lambda y:220-2*y
    for cx,cy,r in [(108,110,40),(445,110,100)]:
        if cx==445:
            s.center((360,110),(551,110),anchors=[(445,110)]);s.center((445,58),(445,163),anchors=[(445,110)])
        else:
            s.center((72,110),(153,110),anchors=[(108,110)]);s.center((108,85),(108,135),anchors=[(108,110)])
    s.center((184,110),(304,110),anchors=[(230,110)])
    s.center((184,220),(226,220));s.center((236,220),(304,220))
    side_thread(s,front,2,mutation);side_thread(s,top,2,mutation)
    # Main axial dimensions: root fillet belongs in the length from head, not an extra station.
    s.hd(X(0),X(10),65,Z(9),Z(9),'10±0,1')
    s.hd(X(10),X(28),65,Z(9),Z(7),'18±0,1' if mutation!='wrong_shank_length' else '19±0,1')
    s.hd(X(31),X(56),65,Z(6),Z(5),'25±0,2' if mutation!='wrong_thread_length' else '24±0,2')
    s.hd(X(0),X(56),151,Z(-9),Z(-5),'56*')
    for yy in (174,264):mark(s,X(5),yy,'А',1 if mutation=='reverse_A' else -1,False,label)
    # Nominal outer thread diameter specified by its designation, not another redundant diameter.
    x=278;s.line((x,Z(6)),(x,Z(-6)),.22);s.arrow(x,Z(6),0,-1);s.arrow(x,Z(-6),0,1)
    s.line((x,Z(-6)),(x,143),.22);s.dtext(x-1.8,132,'M12×1,5' if mutation!='wrong_pitch' else 'M12×2',True)
    s.leader(front((55.5,5.5)),(310,113),(350,113),'1×45°' if mutation!='wrong_tip_chamfer' else '0,5×45°')
    s.vd(234,T(7),T(-7),234,234,'⌀14±0,05' if mutation!='wrong_shank_d' else '⌀15±0,05')
    rough_lead(s,top((19,7)),(262,177),'1,6' if mutation!='wrong_shank_ra' else '3,2')
    rough_lead(s,top((10,-12)),(245,286),'3,2')
    # Head transverse section: two independent reaches from axis and reference radius.
    s.hd(A((-16,0))[0],A((0,0))[0],27,A((-16,7))[1],A((0,9))[1],'16±0,1' if mutation!='wrong_head_left' else '17±0,1')
    s.hd(A((0,0))[0],A((20,0))[0],27,A((0,9))[1],A((20,0))[1],'20±0,1' if mutation!='wrong_head_right' else '21±0,1')
    s.vd(566,A((0,9))[1],A((0,-9))[1],A((11,9))[0],A((11,-9))[0],'18±0,1' if mutation!='wrong_head_height' else '19±0,1')
    s.leader(A((-15,-8)),(350,170),(402,170),'2 фаски 2×45°' if mutation!='wrong_head_chamfer' else '2 фаски 1×45°')
    ang=math.radians(60);p=(11+9*math.cos(ang),9*math.sin(ang));q=(11+12*math.cos(ang),12*math.sin(ang))
    bend=A(q);s.leader(A(p),bend,(541,bend[1]),'R9*')
    # Root fillet enlargement is a clipped real contour. Detail G shows the turned groove.
    s.circle(*front((10.8,8.0)),11,.22);s.line(front((10.8+11/2/math.sqrt(2),8+11/2/math.sqrt(2))),(226,77),.22);s.text(231,74,'Б',label)
    s.text(116,298,'Б',label);s.text(130,298,'(10:1)',3.5)
    p0=D((7,11));p1=D((17,5))
    s.c.saveState();s.c.clipPath(s.path([p0,(p1[0],p0[1]),p1,(p0[0],p1[1])]),stroke=0,fill=0)
    if mutation!='missing_root_detail':outline(s,f,D)
    s.c.restoreState()
    for row in [[(71,335),(70.5,345),(71.5,355),(70.5,365),(71,375)],[(71,375),(91,374.5),(111,375.5),(131,374.5),(151,375.5),(171,375)],[(171,375),(170.5,365),(171,355)]]:
        for p,q in zip(row,row[1:]):s.line(p,q,.22)
    pp=D((11.5+1.5*math.cos(5*math.pi/4),8.5+1.5*math.sin(5*math.pi/4)))
    qq=(pp[0]+14/math.sqrt(2),pp[1]-14/math.sqrt(2));s.leader(pp,qq,(198,qq[1]),'R1,5±0,1' if mutation!='wrong_root' else 'R1,2±0,1')
    # Groove detail taken from main view, rectangle limits through material use thin wavy lines.
    s.circle(*front((29.5,0)),18,.22);s.line(front((29.5+9/math.sqrt(2),9/math.sqrt(2))),(269,81),.22);s.text(275,79,'В',label)
    s.text(350,182,'В',label);s.text(364,182,'(5:1)',3.5)
    xl,yt=E((24,9));xr,yb=E((35,-9))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='missing_groove_detail':
        outline(s,f,E);side_thread(s,E,5,mutation,limit=35)
    s.c.restoreState()
    for x,z in [(xl,7),(xr,6)]:
        s.line((x,E((0,z))[1]),(x-.5,237-11),.22);s.line((x-.5,237-11),(x+.5,237+11),.22);s.line((x+.5,237+11),(x,E((0,-z))[1]),.22)
    s.hd(E((28,0))[0],E((31,0))[0],195,E((28,7))[1],E((31,6))[1],'3±0,1' if mutation!='wrong_groove_length' else '4±0,1')
    s.center((xl-5,237),(342,237));s.center((354,237),(xr+5,237));s.vd(350,E((0,5))[1],E((0,-5))[1],E((29.5,5))[0],E((29.5,-5))[0],'⌀10±0,1' if mutation!='wrong_groove_d' else '⌀11±0,1')
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. Резьба правая, изображение условное.'),(328,'   Поле допуска резьбы не назначено.'),(334,'3. * Размер для справок.'),(340,'4. Масса по условной оболочке резьбы.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Болт с головкой фасонной',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0146.step',ROOT/'SPURV-0146.pdf')
