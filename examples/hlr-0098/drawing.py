"""A2 straight civil rack. Real HLR, two opposed cuts and scaled actual tooth contour."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (45+2*p[0],102-2*p[1])
def top(p):return (45+2*p[0],210-2*p[1])
def A(p):return (330+2*p[0],130-2*p[1])
def B(p):return (570+2*p[0],244-2*p[1])
def D(p):return (50+5*(p[0]-14),308-5*(p[1]-9))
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
def mark(s,x,y,t,direction,mutation):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22)
    s.arrow(x,y,0,direction);s.text(x-3 if x==38 else x+3,y+26 if direction==-1 else y-direction*19,t,5 if mutation=='small_labels' else 7)
def rough(s,x,y,val):
    s.rough(x,y,val);s.line((x-2.5,y-4),(x+2.3,y-4),.22)
def rough_lead(s,tip,end,val):
    x,y=end;b=(x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0098','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
# Detail envelope crops geometry directly. Bottom/right/left limits are thin
# freehand lines (no manufactured edge), and target on main view is circled.
def detail(s,g,mutation=None):
    xl,yl=D((14,18));xr,yr=D((40.5,9))
    s.c.saveState();s.c.clipPath(s.path([(xl,yl),(xr,yl),(xr,yr),(xl,yr)]),stroke=0,fill=0)
    if mutation!='detail_missing':outline(s,g,D)
    s.c.restoreState()
    # thin freehand lower boundary across base, vertical truncated sides
    points=[(xl,yr),(xl+18,yr-1.0),(xl+36,yr+.7),(xl+54,yr-.8),(xl+72,yr+.7),(xl+90,yr-.8),(xl+108,yr+.7),(xl+120,yr-1.0),(xr,yr)]
    for a,b in zip(points,points[1:]):s.line(a,b,.22)
    s.line((xl,D((14,12))[1]),(xl,yr),.22);s.line((xr,D((40.5,12))[1]),(xr,yr),.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0098 - Рейка зубчатая учебная')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(450,73,'А-А',label);s.text(450,190,'А-А' if mutation=='wrong_caption' else 'Б-Б',label)
    X=lambda x:45+2*x;Z=lambda z:102-2*z;T=lambda y:210-2*y
    s.hd(X(0),X(120),35,Z(12),Z(12),'120±0,2')
    s.vd(33,Z(12),Z(0),X(0),X(0),'12±0,1')
    s.hd(X(0),X(18),114,Z(0),Z(12),'18±0,1' if mutation!='wrong_first_tooth' else '19±0,1')
    s.vd(29,T(22),T(0),X(0),X(0),'22±0,1')
    # Hole centers and position identifiers, edges addressed in actual top HLR.
    for i,(h,bd,ed,angle) in enumerate(zip(R['holes'],[(76,174),(253,200)],[(57,174),(278,200)],[16,200]),1):
        cx,cy=top((h['x'],h['y']));r=(6 if i==1 else 3)*2
        ext=r+4;s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)]);s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
        ang=math.radians(angle);tip=(cx+r*math.cos(ang),cy-r*math.sin(ang))
        s.leader(tip,bd,ed,str(i),4)
    for xx in (38,292):
        mark(s,xx,T(8),'А',1 if mutation=='reverse_A' else -1,mutation)
        mark(s,xx,T(15),'Б',1,mutation)
    # Detail source circled; no arrow on boundary of the detail selection.
    cx,cy=front((27.25,14));r=27.5
    s.circle(cx,cy,r,.22)
    # selection radius anchored at upper right of circle exactly
    tip=(cx+r/math.sqrt(2),cy-r/math.sqrt(2))
    s.leader(tip,(135,54),(150,54),'В',label,False)
    s.text(125,234,'В (5:1)',label)
    detail(s,f,mutation)
    # Profile widths/height and pitch, one dimension per independent parameter.
    dx=lambda x:D((x,9))[0];dz=lambda z:D((14,z))[1]
    s.hd(dx(20),dx(32),245,dz(17),dz(17),'12±0,05' if mutation!='wrong_pitch' else '13±0,05')
    s.hd(dx(32),dx(36),257,dz(17),dz(17),'4±0,1')
    s.hd(dx(18),dx(26),319,dz(12),dz(12),'8±0,1' if mutation!='wrong_root_width' else '9±0,1')
    s.vd(32,dz(17),dz(12),dx(20),dx(18),'5±0,1' if mutation!='wrong_height' else '6±0,1')
    s.text(50,331,'7 зубьев; профиль симметричен относительно средней плоскости зуба.',3.5,False)
    # Top and bottom entrances actually visible in corresponding cut.
    xa=lambda x:330+2*x;za=lambda z:130-2*z
    xb=lambda x:570-2*x;zb=lambda z:244-2*z
    # Seat datum on untouched underside from real geometry.
    x,y=412,130
    s.poly([(x,y),(x-1.7,y+3.1),(x+1.7,y+3.1)] if mutation=='inverted_planar_datum' else [(x,y+3.1),(x-1.7,y),(x+1.7,y)],fill=1);s.line((x,y+3.1),(x,y+8),.22);s.rect(x-4,y+8,x+4,y+15,.24);s.text(x,y+13.5,'А',3.5)
    rough_lead(s,(xa(64),za(0)),(490,146),'1,6' if mutation!='wrong_seat_ra' else '3,2')
    # Flatness of seat on actual plane, no datum in flatness frame.
    fx,fy=343,150
    s.rect(fx,fy,fx+22,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24)
    s.poly([(fx+1.2,fy+4.8),(fx+5.0,fy+4.8),(fx+6.0,fy+2.2),(fx+2.2,fy+2.2)],.22)
    s.text(fx+14.5,fy+5.35,'0,04',3.3)
    tip,bend=(xa(22),za(0)),(371,153.5)
    s.line((fx+22,fy+3.5),bend,.22);s.line(bend,tip,.22);dd=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*dd);s.arrow(*tip,dd[0]/m,dd[1]/m)
    # Hole dimensions and counterbore depths measured in table, not repeated in cuts.
    s.leader((xa(8+6),za(12)),(374,91),(388,91),'1')
    s.leader((xb(111+5),zb(0)),(375,258),(389,258),'2')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    s.text(451,275,'Координаты центров от левого и переднего торцов',3.5)
    cols=[318,342,385,428,477,519,554,586];ys=[280,290,300,310]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Сквозное','Цековка','Глубина','Сторона'),('1','8','8','⌀7','⌀12','4±0,1','сверху'),('2','111','15' if mutation!='wrong_mount_coord' else '16','⌀6H7','⌀10','3±0,1','снизу' if mutation!='wrong_side' else 'сверху')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            x=(cols[i]+cols[i+1])/2;y=ys[j]+7
            if j and i==3:s.dtext(x,y,v,dev=dev(.018 if mutation=='wrong_fit' and j==2 else .012 if j==2 else .15,0,j==2))
            elif j and i==4:s.dtext(x,y,v,dev=dev(.3 if mutation=='wrong_cb' and j==1 else .2))
            else:s.text(x,y,v,3.2)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(322,'1. Неуказанные предельные отклонения:'),(328,'   линейных ±0,2 мм, углов ±1°.'),(334,'2. Ra 3,2 боковых поверхностей всех зубьев.'),(340,'3. Поверхность ⌀6H7: Ra 1,6.'),(346,'4. Заусенцы удалить. Профиль зубьев учебный.'),(352,'5. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Рейка зубчатая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0098.step',ROOT/'SPURV-0098.pdf')
