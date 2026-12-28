"""One A2 civil ribbed cover: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (100+p[0],70-p[1])
def top(p):return (100+p[0],185-p[1])
def A(p):return (310+2*p[0],93-2*p[1])
def B(p):return (310+2*p[0],193-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0119','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7100 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7100','display_unit':'кг','decimal_places':3}
def C(p):return (500+2*p[0],193-2*p[1])
def D(p):return (70+5*(p[0]-8),331-5*p[1])
def mask_hatch(s,g,fn,mask,omit=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section'])+([] if omit else closed_loops(mask)):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def removed(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in g['section']:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cap(s,x,y,t,label,scale='2:1'):
    s.text(x,y,t,label);s.text(x+19 if '-' in t else x+12,y,'('+scale+')',3.5)
def oblique_mark(s,p,d,t,label):
    x,y=p;dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m
    s.line((x-2.5*dy,y+2.5*dx),(x+2.5*dy,y-2.5*dx),.65);s.line((x-9*dx,y-9*dy),p,.22);s.arrow(*p,dx,dy);s.text(x-17*dx,y-17*dy+2,t,label)
def detail(s,g,mutation=None):
    xl,yt=D((8,8));xr,yb=D((18,-1))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='detail_missing':hatching(s,g,D);outline(s,g['full'],D)
    s.c.restoreState()
    # Thin freehand upper/right truncation lies only within the cut material.
    points=[(D((10,8))[0],yt),(90,yt-.7),(100,yt+.7),(110,yt-.8),(xr,yt),(xr-.6,301),(xr+.6,311),(xr-.6,321),(xr,331)]
    for a,b in zip(points,points[1:]):s.line(a,b,.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0119 - Крышка ребристая')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch')
    if mutation!='no_B_hatch':mask_hatch(s,b,B,b['rib_mask'],mutation=='wrong_rib_hatch')
    outline(s,b['full'],B);removed(s,c,C,mutation=='no_C_hatch')
    label=5 if mutation=='small_labels' else 7
    cap(s,240,20,'А-А',label);cap(s,310,121,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);cap(s,500,120,'В-В',label);cap(s,96,283,'Г',label,'5:1')
    s.text(500,128,'Сечение на r=32',3.5)
    X=lambda x:100+x;Z=lambda z:70-z;T=lambda y:185-y
    s.center((100,39),(100,74),anchors=[(100,58)])
    s.center((310,131),(310,199),anchors=[(310,169)])
    s.hd(X(-50),X(50),89,Z(0),Z(0),'⌀100±0,2')
    s.hd(X(0),X(62),22,Z(28),Z(22),'62±0,1' if mutation!='wrong_lug_x' else '61±0,1')
    s.vd(30,Z(28),Z(0),X(-19),X(-50),'28±0,1')
    s.vd(42,Z(12),Z(0),X(-50),X(-50),'12±0,1' if mutation!='wrong_base_h' else '13±0,1')
    # Actual top axes and all sectional traces/oblique viewing directions.
    s.center((45,185),(167,185),anchors=[(100,185)]);s.center((100,133),(100,237),anchors=[(100,185)])
    for xx in (28,172):mark(s,xx,185,'А',1 if mutation=='reverse_A' else -1,True,label)
    ang=math.radians(30);u=(math.cos(ang),math.sin(ang))
    for k in (-60,60):oblique_mark(s,top((k*u[0],k*u[1])),(-u[1],-u[0]),'Б',label)
    ang=math.radians(145);u=(math.cos(ang),math.sin(ang));v=(-u[1],u[0])
    for k in (-43,43):oblique_mark(s,top((32*u[0]+k*v[0],32*u[1]+k*v[1])),(-u[0],u[1]),'В',label)
    # Rib names anchored to actual end faces in true plan.
    for q,bd,ed in zip(R['ribs'],[(146,142),(45,146)],[(167,142),(29,146)]):
        a0=math.radians(q['angle_deg']);tip=top((q['end_r']*math.cos(a0),q['end_r']*math.sin(a0)));s.leader(tip,bd,ed,q['id'])
    # Two diametrically opposed through holes in the annular seat.
    for i,(h,bd,ed,angle) in enumerate(zip(R['holes'],[(144,230),(64,134)],[(159,230),(50,134)],[-45,140]),1):
        cx,cy=top((h['x'],h['y']));r=h['diameter']/2
        ext=r+3;s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)]);s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
        ang=math.radians(angle);tip=(cx+r*math.cos(ang),cy-r*math.sin(ang));s.leader(tip,bd,ed,str(i))
    # A true axial cut, central bore and counterbore; radial boss and blind hole.
    xa=lambda x:310+2*x;za=lambda z:93-2*z
    s.center((310,31),(310,97),anchors=[(310,69)])
    s.center((407,69),(439,69),anchors=[(434,69)])
    s.hd(xa(-19),xa(19),13,za(28),za(28),'⌀38±0,1')
    s.hd(xa(-10),xa(10),25,za(28),za(28),'⌀20H7',dev(.027 if mutation=='wrong_bore' else .021,0,True))
    s.hd(xa(-15),xa(15),103,za(0),za(0),'⌀30±0,1')
    s.vd(446,za(22),za(2),xa(62),xa(62),'⌀20±0,1' if mutation!='wrong_lug_d' else '⌀21±0,1')
    s.vd(459,za(16),za(8),xa(62),xa(62),'⌀8+0,15' if mutation!='wrong_lug_hole' else '⌀9+0,15')
    s.center((143,Z(12)),(167,Z(12)),anchors=[(162,Z(12))]);s.vd(180,Z(12),Z(0),X(62),X(50),'12±0,1')
    s.hd(xa(52),xa(62),106,za(8),za(8),'10±0,1' if mutation!='wrong_lug_depth' else '11±0,1')
    # Enlarged, actually clipped section detail of the counterbore step.
    cx,cy=A((13,4));r=14;s.circle(cx,cy,r,.22)
    p=(cx+r/math.sqrt(2),cy+r/math.sqrt(2));s.leader(p,(358,110),(374,110),'Г',label,False)
    detail(s,a,mutation)
    s.vd(133,D((15,4))[1],D((15,0))[1],D((15,4))[0],D((18,0))[0],'4±0,1' if mutation!='wrong_cb_depth' else '5±0,1')
    rough_lead(s,A((-35,0)),(251,110),'1,6' if mutation!='wrong_base_ra' else '3,2')
    # Flatness of symmetric mating face, independently addressed in section B.
    fx,fy=235,204;s.rect(fx,fy,fx+22,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24)
    s.poly([(fx+1.2,fy+4.8),(fx+5.0,fy+4.8),(fx+6.0,fy+2.2),(fx+2.2,fy+2.2)],.22);s.text(fx+14.5,fy+5.35,'0,05',3.3)
    p=B((-30,0));bend=(264,207.5);s.line((fx+22,fy+3.5),bend,.22);s.line(bend,p,.22);dd=(p[0]-bend[0],p[1]-bend[1]);m=math.hypot(*dd);s.arrow(*p,dd[0]/m,dd[1]/m)
    # Rib table independently defines actual projected end address, width, end height and slope.
    s.text(390,218,'Рёбра: угол от +X против часовой стрелки на виде сверху',3.5)
    cols=[230,255,319,381,435,489,550];ys=[222,232,242,252]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','Угол±1°','r±0,1','b±0,1','z±0,1','Уклон'),('Р1','30°' if mutation!='wrong_r1_angle' else '31°','42','8','16','2:5'),('Р2','145°','44' if mutation!='wrong_r2_end' else '45','6' if mutation!='wrong_r2_width' else '7','14','3:8' if mutation!='wrong_slope' else '2:5')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(230,260,'r от оси; b ширина; z от нижней плоскости; уклон наружу Δz:Δr; угол уклона ±1°.',3.5,False)
    s.text(310,273,'Центры от оси: X вправо, Y вверх',3.5)
    cols=[230,254,296,338,389];ys=[277,287,297,307]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Диаметр'),('1','25','-30','⌀6'),('2','-25' if mutation!='wrong_mount_x' else '-24','30','⌀6')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            x=(cols[i]+cols[i+1])/2;y=ys[j]+7
            if j and i==3:s.dtext(x,y,v,dev=dev(.2 if mutation=='wrong_mount_tol' and j==2 else .15))
            else:s.text(x,y,v,3.2)
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Поверхность ⌀20H7: Ra 0,8.'),(334,'3. Цековка ⌀30: Ra 1,6; отверстие ⌀8: Ra 3,2.'),(340,'4. Отверстия 1 и 2 сквозные; дно ⌀8 плоское.'),(346,'5. Заусенцы удалить. Параметры литья не заданы.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Крышка ребристая',material=R['material'],scale='1:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0119.step',ROOT/'SPURV-0119.pdf')
