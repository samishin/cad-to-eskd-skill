"""One-sheet A2; model-driven HLR, two actual cuts, local break in front."""
import math,cadquery as cq
from geometry import ROOT,R,views,components,closed_loops,cut_projection
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (48+2*p[0],132-2*p[1])
def top(p):return (48+2*p[0],330-2*p[1])
def A(p):return (333+2*p[0],130-2*p[1])
def B(p):return (370+2*p[0],260-2*p[1])
def poly_path(s,rows,fn):
    path=s.c.beginPath()
    for row in rows:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    return path
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,exclude=()):
    rows=closed_loops(g['section'])
    s.c.saveState();s.c.clipPath(poly_path(s,rows+list(exclude),fn),stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def cut(s,g,fn,exclude=()):
    hatching(s,g,fn,exclude);outline(s,g['full'],fn)
    for row in exclude:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
# Local section is bounded by an actual non-straight freehand substitute
# on the front projection, not a detached view or a solid line through the hole.
BREAK=[(75.4,99.4),(74.2,104),(75.6,108),(74.3,112),(75.9,116),(74.4,120),(75.5,124),(74.3,128),(75.4,132.5)]
def local_front(s,f,l,mutation):
    poly=[(46,99.4)]+BREAK+[(46,132.5)]
    outer=[(20,5),(589,5),(589,415),(20,415)]
    s.c.saveState();s.c.clipPath(poly_path(s,[outer,poly],lambda p:p),stroke=0,fill=0,fillMode=0)
    outline(s,f,front);s.c.restoreState()
    s.c.saveState();s.c.clipPath(poly_path(s,[poly],lambda p:p),stroke=0,fill=0)
    if mutation!='local_no_hatch':hatching(s,l,front)
    outline(s,l['full'],front);s.c.restoreState()
    for a,b in zip(BREAK,BREAK[1:]):s.line(a,b,.6 if mutation=='local_thick_break' else .22)
def mark(s,x,y,t,direction,h=True,mutation=None):
    if h:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22)
        s.arrow(x,y,0,direction);s.text(x+2 if x==42 else x+1,y-direction*19,t,5 if mutation=='small_labels' else 7)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22)
        s.arrow(x,y,direction,0);s.text(x-direction*12,y+2.5 if y==338 else y-2,t,5 if mutation=='small_labels' else 7)
def rough(s,x,y,val):
    s.rough(x,y,val);s.line((x-2.5,y-4),(x+2.3,y-4),.22)
def rough_lead(s,tip,end,val):
    x,y=end;b=(x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0092','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0092 - Крышка редуктора')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,l=views(solid)
    s.rect(20,5,589,415,.6);local_front(s,f,l,mutation);outline(s,t,top)
    # Longitudinal cut: exclude real exposed rib material (not the whole base).
    base,pocket,ribs=components(R);q=ribs[0].intersect(pocket).clean()
    ribloops=closed_loops(cut_projection(q,1,35,-1,(1,0,0))['section'])
    cut(s,a,A,exclude=[] if mutation=='long_rib_hatched' else ribloops)
    qr=ribs[1].intersect(pocket).clean();bl=closed_loops(cut_projection(qr,0,60,1,(0,1,0))['section'])
    cut(s,b,B,exclude=[] if mutation=='B_long_rib_hatched' else bl)
    s.text(443,68,'А-А',5 if mutation=='small_labels' else 7);s.text(444,199,'В-В' if mutation=='wrong_caption' else 'Б-Б',5 if mutation=='small_labels' else 7)
    X=lambda x:48+2*x;Z=lambda z:132-2*z;T=lambda y:330-2*y
    s.hd(X(0),X(110),82,Z(16),Z(16),'110±0,2')
    s.vd(33,Z(16),Z(0),X(0),X(0),'16±0,1')
    s.text(80,145,'Местный разрез поз. 1',3.3,False)
    # Top true geometry, pocket position & independent coordinate dimensions.
    s.vd(30,T(74),T(0),X(0),X(0),'74±0,2')
    s.vd(38,T(60),T(14),X(14),X(14),'46±0,1')
    s.vd(38,T(14),T(0),X(14),X(0),'14±0,1')
    s.hd(X(14),X(96),342,T(14),T(14),'82±0,1')
    s.hd(X(0),X(14),351,T(0),T(14),'14±0,1')
    # R4 at a known actual filleted corner x18,y18.
    rt=math.sqrt(2);tip=top((18-4/rt,18-4/rt))
    s.leader(tip,(98,280),(124,280),'R4 (4 места)')
    # Four unique mounting identifiers. Counterbore rim for 1, chamfer rim for 4.
    for i,(h,bd,ed,angle) in enumerate(zip(R['holes'],[(77,311),(76,190),(242,280),(242,188)],[(97,311),(94,190),(225,280),(224,188)],[35,-35,145,215]),1):
        cx,cy=top((h['x'],h['y']));r=(5 if i==1 else 4.6 if i==4 else h['diameter']/2)*2
        ext=r+4;s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)]);s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
        ang=math.radians(angle);tip=(cx+r*math.cos(ang),cy-r*math.sin(ang))
        s.leader(tip,bd,ed,str(i),4)
    # Actual rib boundaries addressed from table, not by duplicate dimensions.
    s.leader(top((46,39)),(137,237),(155,237),'Р1')
    s.leader(top((66,50)),(190,205),(209,205),'Р2')
    for xx in (42,274):mark(s,xx,T(35),'А',1 if mutation=='reverse_A' else -1,True,mutation)
    for yy in (174,338):mark(s,X(60),yy,'Б',-1,False,mutation)
    # A-A: cavity depth and one longitudinal unhatched rib; bottom datum.
    xa=lambda x:333+2*x;za=lambda z:130-2*z
    s.vd(320,za(16),za(6),xa(14),xa(14),'10±0,1' if mutation!='wrong_pocket_depth' else '9±0,1')
    s.vd(567,za(12),za(6),xa(96),xa(96),'6±0,1' if mutation!='wrong_rib_height' else '5±0,1')
    # Datum underside, roughness on the actual pocket bottom.
    dx,dy=388,130
    s.poly(([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='old_planar_datum' else [(dx-1.7,dy),(dx+1.7,dy),(dx,dy+3.1)]),fill=1);s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'А',3.5)
    rough_lead(s,(xa(45),za(0)),(450,147),'1,6')
    # B-B: actual transverse rib R1 and longitudinal rib R2; R2 must be
    # excluded from hatch (cut parallel to its own axis).
    xb=lambda y:370+2*y;zb=lambda z:260-2*z
    s.vd(535,zb(10),zb(6),xb(50),xb(50),'4±0,1')
    s.hd(xb(32),xb(39),217,zb(12),zb(12),'7±0,1' if mutation!='wrong_rib_width' else '8±0,1')
    rough_lead(s,(xb(20),zb(6)),(405,222),'3,2' if mutation!='wrong_floor_ra' else '1,6')
    # Parallelism frame linked to actual flange plane, not inferred from geometry.
    fx,fy=533,35
    s.rect(fx,fy,fx+29,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24);s.line((fx+22,fy),(fx+22,fy+7),.24)
    for off in (0,1.8):s.line((fx+1.5+off,fy+5.5),(fx+4.4+off,fy+1.5),.25)
    s.text(fx+14.5,fy+5.35,'0,05',3.3);s.text(fx+25.5,fy+5.35,'А',3.3)
    tip,bend=(xa(105),za(16)),(560,83)
    s.line((fx+14.5,fy+7),bend,.22);s.line(bend,tip,.22);dd=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*dd);s.arrow(*tip,dd[0]/m,dd[1]/m)
    # Hole 4 top chamfer and local specific finish, addressed by table & requirements.
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    # Coordinate and dimension table, all rows distinct; nonapplicable fields dash.
    s.text(167,360,'Координаты центров от левого и переднего торцов',3.5)
    cols=[26,50,91,132,174,225,282];ys=[364,373,382,391,400,409]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Сквозное','Цековка','Глубина'),('1','7','8','⌀6','⌀10','3±0,1'),('2','7','64','⌀6','—','—'),('3','103','21' if mutation=='wrong_coord' else '20','⌀6','—','—'),('4','103','64','⌀8H7','—','—')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            x=(cols[i]+cols[i+1])/2;y=ys[j]+6.5
            if j and i==3:s.dtext(x,y,v,dev=dev(.027 if mutation=='wrong_fit' and j==4 else .015 if j==4 else .15,0,j==4))
            elif j==1 and i==4:s.dtext(x,y,v,dev=dev(.3 if mutation=='wrong_cb' else .2))
            else:s.text(x,y,v,3.2)
    # Rib coordinates other than dimensions specified directly; no closed chain.
    s.text(450,281,'Рёбра от левого и переднего торцов; высота от дна',3.3)
    xcols=[336,365,420,480,550,585];yy=[285,294,303,312]
    for x in xcols:s.line((x,yy[0]),(x,yy[-1]),.22)
    for y in yy:s.line((xcols[0],y),(xcols[-1],y),.22)
    for j,row in enumerate([('Ребро','X нач.','Y нач.','Размер по X','Конец Y'),('Р1','до стенок','32±0,1','до стенок','см. Б-Б'),('Р2','58±0,1','43±0,1','8±0,1','до стенки')]):
        for i,val in enumerate(row):s.text((xcols[i]+xcols[i+1])/2,yy[j]+6.5,val,3.1)
    if mutation=='old_tt_header':s.text(405,316,'Технические требования',3.3,False)
    for y,txt in [(322,'1. Неуказанные предельные отклонения:'),(328,'   линейных ±0,2 мм, углов ±1°.'),(334,'2. Отв. 4: фаска 0,6±0,1×45°, сверху.' if mutation!='wrong_chamfer' else '2. Отв. 4: фаска 0,9±0,1×45°, сверху.'),(340,'3. Поверхность ⌀8H7: Ra 1,6.'),(346,'4. Цековка поз. 1 сверху. Заусенцы удалить.'),(352,'5. Учебное задание. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Крышка редуктора',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0092.step',ROOT/'SPURV-0092.pdf')
