"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (132+2*p[0],110-2*p[1])
def top(p):return (132+2*p[0],194-2*p[1])
def A(p):return (132+2*p[0],238-2*p[1])
def B(p):return (132+2*p[0],290-2*p[1])
def D(p):return (248+5*p[0],130-5*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0142','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0142 - Кольцо разрезное')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.center((200,226),(200,244),anchors=[(200,235)]);s.center((66,278),(66,296),anchors=[(66,287)])
    s.text(132,219,'А-А',label);s.text(132,270,'Б-Б',label);s.text(396,40,'В',label);s.text(409,40,'(5:1)' if mutation!='wrong_scale' else '(2:1)',3.5)
    X=lambda x:132+2*x;Y=lambda y:110-2*y
    s.center((69,110),(220,110),anchors=[(132,110)])
    s.center((132,47),(132,173),anchors=[(132,110)])
    for c,r in (((34,8),3),((33,-9),2.5)):
        x,y=front(c);s.center((x-2*r-4,y),(x+2*r+4,y),anchors=[(x,y)]);s.center((x,y-2*r-4),(x,y+2*r+4),anchors=[(x,y)])
    # Actual cut marks on the two different ears.
    for xx in (55,233):mark(s,xx,Y(8),'А',1 if mutation=='reverse_A' else -1,True,label)
    for xx in (42,250):mark(s,xx,Y(-9),'Б',1,True,label)
    # Radial dimensions through actual true circle centers and arc points.
    for r,deg,txt,end in [(28,135,'R28±0,1',(36,48)),(20,225,'R20±0,1',(38,170))]:
        ang=math.radians(deg);tip=front((r*math.cos(ang),r*math.sin(ang)))
        bend=front(((r+10)*math.cos(ang),(r+10)*math.sin(ang)))
        if r==28 and mutation=='wrong_radius':txt='R29±0,1'
        s.leader(tip,bend,end if abs(end[1]-bend[1])<.1 else (end[0],bend[1]),txt)
    # Edge view and stock thickness; no fabricated gap in projection.
    s.line((212,188),(227,188),.22);s.line((212,194),(227,194),.22);s.line((225,176),(225,201),.22);s.arrow(225,188,0,1);s.arrow(225,194,0,-1);s.dtext(223.2,178,'3±0,05' if mutation!='wrong_thickness' else '3,2±0,05',True)
    rough_lead(s,top((-10,3)),(88,180),'3,2' if mutation!='wrong_face_ra' else '6,3')
    # Enlarged detail uses actual HLR clipped at x=22, with freehand limit only where material continues.
    s.circle(*front((30,-1)),35,.22);s.line(front((30+17.5/math.sqrt(2),-1+17.5/math.sqrt(2))),(244,56),.22);s.text(250,53,'В',label)
    xl,yt=D((22,20));xr,yb=D((42,-20))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='detail_missing':outline(s,f,D)
    s.c.restoreState()
    yy=math.sqrt(28**2-22**2)
    for lo,hi in [(-yy,-3),(3,yy)]:
        pts=[(xl,D((0,lo))[1]),(xl-.6,D((0,lo+3))[1]),(xl+.6,D((0,(lo+hi)/2))[1]),(xl-.6,D((0,hi-3))[1]),(xl,D((0,hi))[1])]
        for p,q in zip(pts,pts[1:]):s.line(p,q,.22)
    s.vd(475,D((0,3))[1],D((0,-3))[1],D((34,3))[0],D((34,-3))[0],'6*' if mutation!='wrong_gap' else '7*')
    for c,r in (((34,8),3),((33,-9),2.5)):
        x,y=D(c);s.center((x-5*r-4,y),(x+5*r+4,y),anchors=[(x,y)]);s.center((x,y-5*r-4),(x,y+5*r+4),anchors=[(x,y)])
    # Ears identified at their actual rounded ends; table defines each independent arc and bore center.
    s.leader(D((39,8)),(461,78),(480,78),'1')
    s.leader(D((40,-9)),(469,206),(486,206),'2')
    # Bore sizes are on sectioned diameter, not the chamfer entrance; one-sided chamfer measured in A-A.
    s.hd(A((32,0))[0],A((36,0))[0],255,A((32,0))[1],A((36,0))[1],'⌀4+0,1' if mutation!='wrong_hole1' else '⌀5+0,1',short=True)
    s.hd(B((-35.5,0))[0],B((-30.5,0))[0],304,B((-35.5,0))[1],B((-30.5,0))[1],'⌀5+0,1' if mutation!='wrong_hole2' else '⌀4+0,1',short=True)
    # Local enlarged chamfer section (actual A-A) to ensure a readable chamfer callout.
    def E(p):return (357+10*(p[0]-34),270-10*p[1])
    xl2,yt2=E((29,4));xr2,yb2=E((39.5,-1))
    s.c.saveState();s.c.clipPath(s.path([(xl2,yt2),(xr2,yt2),(xr2,yb2),(xl2,yb2)]),stroke=0,fill=0)
    if mutation!='detail_chamfer_missing':cut(s,a,E)
    s.c.restoreState()
    s.center((357,235),(357,276),anchors=[(357,255)])
    s.circle(*A((34,1.5)),10,.22);s.line(A((34+5/math.sqrt(2),1.5+5/math.sqrt(2))),(229,222),.22);s.text(235,220,'Г',label)
    s.text(357,231,'Г',label);s.text(370,231,'(10:1)',3.5)
    # E left edge is an artificial clipping limit through material, expressed with thin freehand.
    for pp,qq in zip([(xl2,240),(xl2-.5,249),(xl2+.5,259),(xl2,270)],[(xl2-.5,249),(xl2+.5,259),(xl2,270)]):s.line(pp,qq,.22)
    s.leader(E((36.5,2.5)),(397,230),(456,230),'1×45°' if mutation!='wrong_chamfer' else '0,5×45°')
    # Coordinate table: in plan, origin ring center, axes +X right/+Y up. Arc and hole centers independently scoped.
    s.text(25,324,'Координаты от центра кольца, мм',3.5,False)
    cols=[25,45,89,127,169,209,249];ys=[329,339,349,359]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Ушко','X дуги±0,1','Y дуги±0,1','R±0,1','X отв.±0,1','Y отв.±0,1'),('1','34','8','5' if mutation!='wrong_r1' else '6','34','8'),('2','34','-9','6','33' if mutation!='wrong_hole_center' else '34','-9')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    # TT above stamp; put general tolerance there, not a fictional standard ring specification.
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. Торцы ушек – полуокружности;'),(328,'   прямые стороны касательны к ним.'),(334,'3. X вправо, Y вверх на главном виде.'),(340,'4. Ra 3,2 на двух плоских сторонах.'),(346,'5. * Размер для справок.'),(352,'6. Заусенцы удалить. Не для производства.')]:
        if mutation=='wrong_note' and y==340:txt='4. Ra 6,3 на двух плоских сторонах.'
        s.text(405,y,txt,3.3,False)
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Кольцо разрезное',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0142.step',ROOT/'SPURV-0142.pdf')
