"""One A2 civil packaging cam: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops,contour
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (125+2*p[0],100-2*p[1])
def top(p):return (125+2*p[0],220-2*p[1])
def A(p):return (365+2*p[0],108-2*p[1])
def B(p):return (365+2*p[0],195-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0126','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def D(p):return (495+5*p[0],250-5*p[1])
def detail(s,g,mutation=None):
    xl,yt=D((-9,8.5));xr,yb=D((11,-8.5))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='detail_missing':outline(s,g,D)
    s.c.restoreState()
    # Open freehand boundary in material, no invented manufactured contour.
    pts=[(xl,yt),(470,yt-.7),(490,yt+.7),(510,yt-.7),(530,yt+.7),(xr,yt),(xr-.6,225),(xr+.6,245),(xr-.6,265),(xr+.6,285),(xr,yb),(530,yb-.7),(510,yb+.7),(490,yb-.7),(470,yb+.7),(xl,yb),(xl-.6,275),(xl+.6,255),(xl-.6,235),(xl+.6,215),(xl,yt)]
    for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0126 - Кулачок дисковый')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(365,45,'А-А',label);s.text(365,135,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);s.text(495,188,'В',label);s.text(508,188,'(5:1)',3.5)
    X=lambda x:125+2*x;Z=lambda z:100-2*z;T=lambda y:220-2*y
    s.hd(X(-14),X(14),42,Z(22),Z(22),'⌀28±0,1')
    s.vd(38,Z(22),Z(0),X(-14),X(-36),'22±0,1' if mutation!='wrong_hub_height' else '23±0,1')
    s.vd(48,Z(12),Z(0),X(-36),X(-36),'12±0,1')
    s.center((125,51),(125,106),anchors=[(125,76)])
    # Actual plan axes, concentric holes and independent third arc center.
    s.center((48,220),(203,220),anchors=[(125,220)])
    s.center((125,142),(125,286),anchors=[(125,220)])
    for c in R['contour']['arcs']:
        cx,cy=top((c['x'],c['y']));ext=9 if c['id']!='К3' else 6
        s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)])
        s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
    # A and B cuts are opposed, and their marks are staggered to keep letters clear.
    for xx in (42,208):mark(s,xx,T(0),'А',1 if mutation=='reverse_A' else -1,True,label)
    for xx in (30,220):mark(s,xx,T(-6),'Б',1,True,label)
    # Radial identifiers at actual arc points, radii and centers specified once in table.
    for i,(r,row,end) in enumerate(zip(R['contour']['arcs'],contour(R['contour']['arcs']),[30,228,150])):
        p0,pm,p1,p2,_,_=row;tip=top(pm);center=top((r['x'],r['y']));dx,dy=tip[0]-center[0],tip[1]-center[1];m=math.hypot(dx,dy);bend=(tip[0]+15*dx/m,tip[1]+15*dy/m)
        if i==2 and mutation=='wrong_radial_address':bend=(bend[0]+3,bend[1])
        s.leader(tip,bend,(end,bend[1]),r['id'])
    # Hole IDs are on the actual entrances, and coordinates refer to the arc-center table.
    for x,y,r,angle,bd,ed,ident in [(-18,-12,6,150,(70,225),(57,225),'1'),(22,-6,10,-30,(185,260),(200,260),'2')]:
        cx,cy=top((x,y));ang=math.radians(angle);tip=(cx+r*math.cos(ang),cy-r*math.sin(ang));s.leader(tip,bd,ed,ident)
    # Enlarged local contour of the actual bore and keyway.
    cx,cy=top((0,0));r0=32;s.circle(cx,cy,r0,.22)
    tip=(cx+r0/math.sqrt(2),cy-r0/math.sqrt(2));s.leader(tip,(180,193),(205,193),'В',label,False)
    detail(s,t,mutation)
    s.center((448,250),(553,250),anchors=[(495,250)])
    s.center((495,203),(495,209));s.center((495,291),(495,297))
    # True bore diameter normal to keyway. Displace text from the axis intersection.
    s.line((495,210),(495,290),.22);s.arrow(495,210,0,-1);s.arrow(495,290,0,1)
    s.dtext(493.2,230,'⌀16H7',True,dev(.027 if mutation=='wrong_fit' else .018,0,True))
    s.vd(565,237.5,262.5,546.5,546.5,'5±0,05' if mutation!='wrong_key_width' else '6±0,05')
    s.hd(455,546.5,307,250,250,'18,3±0,05' if mutation!='wrong_key_depth' else '18,4±0,05')
    # Actual axial cuts identify through bore/key and the separately addressed counterbore.
    s.center((365,59),(365,114),anchors=[(365,84)])
    s.center((365,146),(365,201),anchors=[(365,171)])
    s.leader(B((-22-5,12)),(302,141),(288,141),'2')
    # Hub top face Ra3.2 and longitudinal bottom seating face roughness author values.
    rough_lead(s,A((-11,22)),(319,53),'3,2' if mutation!='wrong_hub_ra' else '1,6')
    # Three-center exact geometry table. Coordinates independent, angles are derived.
    s.text(327,224,'Центры дуг от оси ступицы: X вправо, Y вверх',3.5)
    cols=[235,265,312,359,416];ys=[228,238,248,258,268]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Дуга','X±0,1','Y±0,1','R±0,1'),('К1','-18','-12','18'),('К2','22','-6','14' if mutation!='wrong_r2' else '15'),('К3','3' if mutation!='wrong_c3' else '4','24','12')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(235,275,'Обход К1–К2–К3 против часовой стрелки; наружные общие касательные.',3.5,False)
    # Separate hole table refers to centers without redundant coordinate dimensions.
    cols=[235,257,290,332,390];ys=[280,290,300,310]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','Центр','Сквозное','Цековка сверху'),('1','К1','⌀6','—'),('2','К2' if mutation!='wrong_hole_center' else 'К3','⌀5','⌀10+0,2, гл. 3±0,1' if mutation!='wrong_cb_depth' else '⌀10+0,2, гл. 4±0,1')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            x=(cols[i]+cols[i+1])/2;y=ys[j]+7
            if j and i==2:s.dtext(x,y,v,dev=dev(.2 if mutation=='wrong_hole_tol' and j==2 else .15))
            else:s.text(x,y,v,3.2)
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Наружный некруглый контур: Ra 1,6.'),(334,'3. Поверхность ⌀16H7: Ra 0,8.'),(340,'4. Паз сквозной, авторский.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Кулачок дисковый',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0126.step',ROOT/'SPURV-0126.pdf')
