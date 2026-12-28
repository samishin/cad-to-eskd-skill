"""One A2 civil guide roller: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (50+2*p[0],110-2*p[1])
def top(p):return (260+2*p[0],110-2*p[1])
def A(p):return (50+2*p[0],260-2*p[1])
def B(p):return (270+2*p[0],260-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0122','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def right(p):return (385+2*p[0],110-2*p[1])
def D(p):return (355+5*(p[0]-23),290-5*(p[1]-16))
def removed(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in g['section']:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def view_arrow(s,tail,tip,legacy=False):
    dx,dy=tip[0]-tail[0],tip[1]-tail[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    s.line(tail,tip,.22)
    if legacy:s.arrow(*tip,ux,uy);return
    head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
    s.poly([tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)],fill=1)
def detail(s,g,mutation=None):
    xl,yt=D((23,25));xr,yb=D((44,16))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if mutation!='detail_missing':outline(s,g,D)
    s.c.restoreState()
    # Thin, freehand truncations are not machined edges.
    points=[(xl,D((23,24))[1]),(xl-.6,260),(xl+.6,270),(xl-.6,280),(xl,yb),(370,yb-.7),(385,yb+.7),(400,yb-.8),(415,yb+.7),(430,yb-.8),(445,yb+.7),(xr,yb),(xr-.6,280),(xr+.6,270),(xr,D((44,21))[1])]
    for a,b in zip(points,points[1:]):s.line(a,b,.22)
def radial(s,c,r,angle,off,end,t,mutation=None):
    a=math.radians(angle);dx,dy=math.cos(a),-math.sin(a);tip=(c[0]+r*dx,c[1]+r*dy);bend=(c[0]+off*dx,c[1]+off*dy)
    if mutation=='bad_radius_arrow':bend=(bend[0]+3,bend[1])
    s.leader(tip,bend,(end,bend[1]),t)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0122 - Ролик направляющий')
    solid=cq.importers.importStep(str(step)).val();f,l,r,a,b=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,l,top)
    if mutation!='missing_right':outline(s,r,right)
    cut(s,a,A,mutation=='no_A_hatch');removed(s,b,B,mutation=='no_B_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(120,190,'А-А',label);s.text(270,211,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);s.text(385,50,'Г',label)
    s.text(407,225,'В',label);s.text(420,225,'(5:1)',3.5)
    X=lambda x:50+2*x;Z=lambda z:110-2*z
    s.center((44,110),(196,110),anchors=[(100,110)])
    for cx,cy,radius in [(260,110,48),(385,110,48),(270,260,36)]:
        s.center((cx-radius-5,cy),(cx+radius+5,cy),anchors=[(cx,cy)])
        s.center((cx,cy-radius-5),(cx,cy+radius+5),anchors=[(cx,cy)])
    s.hd(X(0),X(70),35,Z(23),Z(19.5),'70±0,2')
    s.hd(X(0),X(25),48,Z(23),Z(24),'25±0,1' if mutation!='wrong_track1_end' else '26±0,1')
    s.hd(X(29),X(39),172,Z(-18),Z(-18),'10±0,1' if mutation!='wrong_neck_length' else '11±0,1')
    s.vd(32,Z(24),Z(-24),X(1),X(1),'⌀48h6',dev(0,-.025 if mutation=='wrong_fit1' else -.016,True))
    s.vd(204,Z(21),Z(-21),X(68.5),X(68.5),'⌀42h7',dev(0,-.016 if mutation=='wrong_fit2' else -.025,True))
    s.vd(317,B((0,18))[1],B((0,-18))[1],270,270,'⌀36±0,1' if mutation!='wrong_neck_d' else '⌀37±0,1')
    # Right end view displaced, arrow points left (observer +X).
    view_arrow(s,(214,48),(199,48),mutation=='small_view_arrow');s.text(219,42,'Г',label)
    # Axial source plane in the actual left end view.
    for yy in (55,165):mark(s,260,yy,'А',1 if mutation=='reverse_A' else -1,False,label)
    # Transverse section through the middle neck, source is the axial section.
    for yy in (205,315):mark(s,120,yy,'Б',-1,False,label)
    # Real chamfers, distinct by end; no symbolic inferred geometry.
    s.leader(A((.5,23.5)),(34,194),(57,194),'1±0,1×45°' if mutation!='wrong_chamfer_left' else '2±0,1×45°')
    s.leader(A((69.25,20.25)),(205,197),(235,197),'1,5±0,1×45°' if mutation!='wrong_chamfer_right' else '1±0,1×45°')
    xa=lambda x:50+2*x;za=lambda z:260-2*z
    s.center((44,260),(117,260),anchors=[(80,260)]);s.center((131,260),(196,260),anchors=[(176,260)])
    s.vd(32,za(14),za(-14),xa(0),xa(0),'⌀28±0,1' if mutation!='wrong_cb_left_d' else '⌀29±0,1')
    s.vd(205,za(11),za(-11),xa(70),xa(70),'⌀22±0,1' if mutation!='wrong_cb_right_d' else '⌀23±0,1')
    s.line((125,za(8)),(125,za(-8)),.22);s.arrow(125,za(8),0,-1);s.arrow(125,za(-8),0,1)
    s.dtext(123.2,255.5,'⌀16H7',True,dev(.027 if mutation=='wrong_bore_fit' else .018,0,True))
    s.hd(xa(0),xa(12),321,za(-14),za(-14),'12±0,1' if mutation!='wrong_cb_left_depth' else '13±0,1')
    s.hd(xa(62),xa(70),321,za(-11),za(-11),'8±0,1' if mutation!='wrong_cb_right_depth' else '9±0,1')
    rough_lead(s,front((10,-24)),(70,180),'0,8' if mutation!='wrong_track1_ra' else '1,6')
    rough_lead(s,front((55,-21)),(170,178),'1,6' if mutation!='wrong_track2_ra' else '0,8')
    # Source area and exact 5:1 HLR detail of both transition groups.
    cx,cy=front((34,19));r0=24;s.circle(cx,cy,r0,.22)
    p=(cx+r0/math.sqrt(2),cy-r0/math.sqrt(2));s.leader(p,(150,45),(164,45),'В',label,False)
    detail(s,f,mutation)
    radial(s,D((25,22)),10,45,25,397,'R2±0,2' if mutation!='wrong_r1' else 'R3±0,2',mutation)
    radial(s,D((29,20)),10,225,-18,410,'R2±0,2' if mutation!='wrong_r2' else 'R1±0,2')
    radial(s,D((39,19.5)),7.5,315,-11.3,413,'R1,5±0,2' if mutation!='wrong_r3' else 'R2±0,2')
    radial(s,D((41.5,20)),5,135,13.4,455,'R1±0,2' if mutation!='wrong_r4' else 'R2±0,2')
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Поверхность ⌀16H7: Ra 0,8.'),(334,'3. Цековка ⌀28: Ra 1,6; ⌀22: Ra 3,2.'),(340,'4. Поверхность ⌀36: Ra 3,2.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Ролик направляющий',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0122.step',ROOT/'SPURV-0122.pdf')
