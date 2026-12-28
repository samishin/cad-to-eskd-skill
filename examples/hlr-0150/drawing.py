"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (65+2*p[0],110-2*p[1])
def top(p):return (65+2*p[0],275-2*p[1])
def Bottom(p):return (340+2*p[0],175-2*(p[1]+70))
def A(p):return (340+2*p[0],228-2*p[1])
def B(p):return (540+2*p[0],283-2*p[1])
def C(p):return (65+2*p[0],335-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0150','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def view_arrow(s,tail,tip,legacy=False):
    dx,dy=tip[0]-tail[0],tip[1]-tail[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    s.line(tail,tip,.22)
    if legacy:s.arrow(*tip,ux,uy);return
    head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
    s.poly([tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)],fill=1)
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
    s=S(pdf);s.c.setTitle('СПУРВ.0150 - Плита с лунками')
    solid=cq.importers.importStep(str(step)).val();f,t,bot,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,bot,Bottom)
    for name,g,fn in [('A',a,A),('B',b,B),('C',c,C)]:cut(s,g,fn,mutation=='no_'+name+'_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(440,22,'В',label);s.text(480,187,'А-А',label);s.text(520,242,'Б-Б',label);s.text(165,293,'Г-Г',label)
    X=lambda x:65+2*x;Y=lambda y:275-2*y;Z=lambda z:110-2*z
    s.hd(X(0),X(100),45,Z(18),Z(18),'100±0,2')
    s.vd(46,Z(18),Z(0),X(0),X(0),'18±0,1' if mutation!='wrong_thickness' else '19±0,1')
    s.vd(28,Y(70),Y(0),X(0),X(0),'70±0,2')
    view_arrow(s,(165,131),(165,116),mutation=='legacy_view_arrow');s.text(178,124,'В',label)
    # Opposed true section arrows, not inferred hidden lines.
    for xx in (45,282):mark(s,xx,Y(25),'А',1 if mutation=='reverse_A' else -1,True,label)
    for xx in (36,292):mark(s,xx,Y(42),'Б',1,True,label)
    for xx in (55,275):mark(s,xx,Y(62),'Г',-1,True,label)
    # Actual four circles, independent addressed columns in coordinate table.
    for e in R['sockets']+R['holes']:
        x,y=e['center'];rad=math.sqrt(2*e['radius']*e['depth']-e['depth']**2) if 'radius' in e else e['diameter']/2
        cx,cy=top((x,y));ext=2*rad+4
        s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)]);s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
    for e in R['holes']:
        cx,cy=Bottom((e['center'][0],-e['center'][1]));ext=e['diameter']+4
        s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)]);s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
    for x,y,r,deg,bend,end,ident in [(25,25,math.sqrt(115),150,(84,199),(69,199),'Л1'),(65,42,math.sqrt(203),35,(231,160),(249,160),'Л2'),(12,62,3,-40,(105,163),(119,163),'1'),(85,15,4,-35,(251,258),(264,258),'2')]:
        q=math.radians(deg);tip=top((x+r*math.cos(q),y+r*math.sin(q)))
        s.leader(tip,bend,end,ident)
    # Local lower rebate dimensions on actual bottom view and section G-G.
    s.hd(500,540,181,175,175,'20±0,1' if mutation!='wrong_step_x' else '21±0,1')
    s.vd(556,125,175,540,540,'25±0,1' if mutation!='wrong_step_y' else '26±0,1')
    s.line((265,327),(280,327),.22);s.line((225,335),(280,335),.22);s.line((278,319),(278,341),.22);s.arrow(278,327,0,1);s.arrow(278,335,0,-1);s.line((278,319),(297,319),.22);s.text(287.5,317,'4±0,1' if mutation!='wrong_step_depth' else '5±0,1')
    s.center((89,294),(89,340),anchors=[(89,317)])
    # Radius leaders point to exact meridional arcs, directions toward their real centers.
    def spherical(fn,x,zcenter,r,deg):
        q=math.radians(deg);tip=fn((x+r*math.sin(q),zcenter-r*math.cos(q)))
        bend=fn((x+(r-6)*math.sin(q),zcenter-(r-6)*math.cos(q)))
        return tip,bend
    tip,bend=spherical(A,25,27,14,-30)
    s.leader(tip,bend,(341,bend[1]),'Сфера R14±0,1' if mutation!='wrong_radius1' else 'Сфера R15±0,1')
    tip,bend=spherical(B,-65,29,18,-30)
    s.leader(tip,bend,(350,bend[1]),'Сфера R18±0,1' if mutation!='wrong_radius2' else 'Сфера R19±0,1')
    # True axial depth from plane to deepest point, drawn without duplicate mouth diameter.
    s.line((390+2*math.sqrt(115),192),(388,192),.22);s.line((410+2*math.sqrt(203),247),(408,247),.22)
    for x,y0,y1,txt in [(390,192,202,'5±0,1' if mutation!='wrong_depth1' else '6±0,1'),(410,247,261,'7±0,1' if mutation!='wrong_depth2' else '8±0,1')]:
        s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.line((x,y0),(x,y0-9),.22);s.line((x,y0-9),(x+21,y0-9),.22);s.text(x+10.5,y0-11,txt)
    # Different explicitly assigned surface roughnesses; point at true cap, distinct from radius arrow.
    for fn,x,zc,r,end,val in [(A,25,27,14,(418,189),'1,6'),(B,-65,29,18,(442,242),'3,2')]:
        ang=math.radians(35);tip=fn((x+r*math.sin(ang),zc-r*math.cos(ang)))
        rough_lead(s,tip,end,'6,3' if mutation=='wrong_ra' and fn==A else val)
    # Each center of a spherical cap is in plan; depth fixes its vertical position.
    s.text(25,347,'Координаты от левого нижнего угла вида сверху, мм',3.5,False)
    cols=[25,49,100,151,216,287];ys=[351,361,371,381,391,401]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Элем.','X±0,1','Y±0,1','Размер','Примечание'),('Л1','25','25','см. А-А','Лунка'),('Л2','65','42' if mutation!='wrong_socket2_y' else '43','см. Б-Б','Лунка'),('1','12','62','⌀6+0,1','Сквозное'),('2','85','15','⌀8+0,1' if mutation!='wrong_hole2' else '⌀9+0,1','Сквозное')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            xx=(cols[i]+cols[i+1])/2;yy=ys[j]+7
            if i==3 and j in (3,4):s.dtext(xx,yy,v.split('+')[0],dev=('+0,2' if mutation=='wrong_hole_tol' and j==4 else '+0,1',''))
            else:s.text(xx,yy,v,3.2)
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. X вправо, Y вверх на виде сверху.'),(328,'3. Оси лунок нормальны к верхней плоскости.'),(334,'4. Лунки сферические, авторские.'),(340,'5. Отверстия 1, 2 сквозные.'),(346,'6. Заусенцы удалить.'),(352,'7. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Плита с лунками',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0150.step',ROOT/'SPURV-0150.pdf')
