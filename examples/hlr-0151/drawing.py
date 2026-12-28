"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (65+2*p[0],115-2*p[1])
def top(p):return (65+2*p[0],285-2*p[1])
def Side(p):return (480+2*p[0],115-2*p[1])
def A(p):return (340+2*p[0],221-2*p[1])
def B(p):return (340+2*p[0],323-2*p[1])
def C(p):return (65+2*p[0],385-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0151','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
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
    s=S(pdf);s.c.setTitle('СПУРВ.0151 - Корпус с седлом')
    solid=cq.importers.importStep(str(step)).val();f,t,side,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,side,Side)
    for name,g,fn in [('A',a,A),('B',b,B),('C',c,C)]:cut(s,g,fn,mutation=='no_'+name+'_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(440,135,'А-А',label);s.text(467,237,'Б-Б',label);s.text(165,300,'В-В',label)
    X=lambda x:65+2*x;Y=lambda y:285-2*y;Z=lambda z:115-2*z
    s.hd(X(0),X(100),20,Z(40),Z(40),'100±0,2')
    s.vd(45,Z(40),Z(0),X(0),X(0),'40±0,1' if mutation!='wrong_height' else '41±0,1')
    s.vd(30,Y(70),Y(0),X(0),X(0),'70±0,2')
    # Saddle dimensions from actual circular meridian; center position in coordinate table.
    q=math.radians(-40);tip=front((75+16*math.sin(q),48-16*math.cos(q)));bend=front((75+7*math.sin(q),48-7*math.cos(q)))
    s.leader(tip,bend,(150,bend[1]),'С R16±0,1' if mutation!='wrong_saddle_r' else 'С R17±0,1')
    s.line((X(75)+2*math.sqrt(192),35),(X(75)-2,35),.22)
    s.line((X(75),35),(X(75),51),.22);s.arrow(X(75),35,0,-1);s.arrow(X(75),51,0,1)
    s.line((X(75),35),(X(75),27),.22);s.line((X(75),27),(X(75)+21,27),.22);s.text(X(75)+10.5,25,'8±0,1' if mutation!='wrong_saddle_depth' else '9±0,1')
    # Actual plan centers, independent labels.
    for cx,cy,r in [(30,35,14),(12,12,6)]:
        x,y=top((cx,cy));ext=2*r+4;s.center((x-ext,y),(x+ext,y),anchors=[(x,y)]);s.center((x,y-ext),(x,y+ext),anchors=[(x,y)])
    s.center((X(75),Y(70)-5),(X(75),Y(0)+5))
    q=math.radians(35);tip=top((30+14*math.cos(q),35+14*math.sin(q)));bend=top((30+22*math.cos(q),35+22*math.sin(q)))
    s.leader(tip,bend,(183,bend[1]),'К1 ⌀28±0,1' if mutation!='wrong_v_d' else 'К1 ⌀29±0,1')
    s.leader(top((12+6/math.sqrt(2),12+6/math.sqrt(2))),(107,251),(128,251),'1')
    # Left side view is the actual perpendicular mouth of the orthogonal pocket.
    cx,cy=Side((-35,21));s.center((cx-26,cy),(cx+26,cy),anchors=[(cx,cy)]);s.center((cx,cy-26),(cx,cy+26),anchors=[(cx,cy)])
    tip=Side((-35+10/math.sqrt(2),21+10/math.sqrt(2)));bend=Side((-35+17/math.sqrt(2),21+17/math.sqrt(2)))
    s.leader(tip,bend,(470,bend[1]),'К2 ⌀20±0,1' if mutation!='wrong_h_d' else 'К2 ⌀21±0,1')
    s.vd(487,73,115,cx,480,'21±0,1' if mutation!='wrong_h_z' else '22±0,1')
    rough_lead(s,Side((-35+10/math.sqrt(2),21-10/math.sqrt(2))),(452,103),'3,2' if mutation!='wrong_h_ra' else '6,3')
    # Cut source marks: A along Y=35; B X=30 (view from +X); C Y=12.
    for xx in (45,282):mark(s,xx,Y(35),'А',1 if mutation=='reverse_A' else -1,True,label)
    for yy in (139,291):mark(s,X(30),yy,'Б',-1,False,label)
    for xx in (45,282):mark(s,xx,Y(12),'В',-1,True,label)
    # A-A through both communicating pockets: depth measured to actual flat blind end.
    s.hd(340,444,227,221,221-2*11,'52±0,1' if mutation!='wrong_h_depth' else '51±0,1')
    # B-B shows real remaining floor on either side of the orthogonal bore.
    s.line((382,243),(390,243),.22);s.vd(388,243,291,388,388,'24±0,1' if mutation!='wrong_v_depth' else '23±0,1')
    s.center((334,179),(450,179),anchors=[(400,179)]);s.center((400,136),(400,203),anchors=[(400,179)])
    s.center((380,281),(440,281),anchors=[(410,281)]);s.center((410,237),(410,306),anchors=[(410,281)])
    # Distinct internal surfaces roughness, both attached to real cylindrical edge.
    rough_lead(s,B((49,30)),(425,239),'1,6' if mutation!='wrong_v_ra' else '3,2')
    ang=math.radians(35);tip=A((75+16*math.sin(ang),48-16*math.cos(ang)))
    rough_lead(s,tip,(513,140),'3,2' if mutation!='wrong_saddle_ra' else '6,3')
    # C-C through the stepped mounting hole. All three bore dimensions refer to real edges.
    s.hd(77,101,296,305,305,'⌀12±0,1' if mutation!='wrong_cb_d' else '⌀13±0,1')
    s.hd(81,97,392,385,385,'⌀8±0,1' if mutation!='wrong_mount_d' else '⌀9±0,1')
    s.vd(48,305,317,77,77,'6±0,1' if mutation!='wrong_cb_depth' else '7±0,1')
    s.center((89,302),(89,386),anchors=[(89,345)])
    # Compact center coordinate table, no redundant dimensions for the same common plane.
    s.text(495,43,'Центры, мм',3.5,False)
    cols=[497,519,552,585];ys=[48,59,70,81,92,103]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Элем.','X±0,1','Y±0,1'),('К1','30','35'),('К2','—','см. К1'),('С','75' if mutation!='wrong_saddle_x' else '76','—'),('1','12','12' if mutation!='wrong_mount_y' else '13')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,325,'Технические требования',3.3,False)
    for y,txt in [(330,'1. Неуказанные предельные отклонения:'),(335,'    линейных ±0,2 мм, углов ±1°.'),(340,'2. X вправо, Y вверх от левого нижнего угла вида сверху.'),(345,'3. Оси карманов К1 и К2 в плоскости А-А.'),(350,'4. Седло С сквозное вдоль Y. Отв. 1 сквозное.'),(355,'5. Заусенцы удалить. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Корпус с седлом',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0151.step',ROOT/'SPURV-0151.pdf')
