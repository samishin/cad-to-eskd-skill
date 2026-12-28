from roughness_symbol import general_finish
"""A2 drawing for the fixed, authored educational measuring V-block."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi):
    a=deviation_display(hi,0);assert a['layout']=='stack';return a['upper'],a['lower']
def front(p):return (52+2*p[0],110-2*p[1])
def top(p):return (52+2*p[0],145-2*p[1])
def A(p):return (335+2*p[0],110-2*p[1])
def B(p):return (335+2*p[0],263-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,only=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if only:
        for row in loops:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,axis,direction,label_size=7):
    if axis=='h':
        s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-.5 if x==259 else x-4,y-direction*19,t,label_size)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y-1 if y==138 else y-4,t,label_size)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0067','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0067 - Опора призматическая')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    cut(s,a,A,only=mutation=='A_section_only');cut(s,b,B,only=mutation=='B_section_only')
    s.text(435,18,'Б-Б' if mutation=='wrong_A_label' else 'А-А',7 if mutation!='small_image_labels' else 5);s.text(435,163,'Б-Б',7 if mutation!='small_image_labels' else 5)
    F=lambda y:52+2*y;Z=lambda z:110-2*z;T=lambda x:145+2*x
    # Overall, central block width and offset, axial position of V vertex.
    s.hd(F(0),F(100),127,Z(0),Z(0),'100±0,2')
    s.hd(F(22),F(78),20,Z(38),Z(38),'56±0,1')
    s.hd(F(0),F(22),76,Z(12),Z(12),'22±0,1')
    s.vd(35,Z(38),Z(0),F(22),F(0),'38±0,1')
    s.vd(269,Z(12),Z(0),F(100),F(100),'12±0,1')
    # Datum and addressed left sidewall normal to datum A.
    x,y=190,110
    s.poly([(x,y),(x-1.7,y+3.1),(x+1.7,y+3.1)] if mutation=='inverted_planar_datum' else [(x,y+3.1),(x-1.7,y),(x+1.7,y)],fill=1)
    s.line((x,y+3.1),(x,y+8),.22);s.rect(x-4,y+8,x+4,y+15,.24);s.text(x,y+13.5,'А',3.5)
    # V-groove angular dimension, exact vertex and rays along the two planar flanks.
    vx,vy=front((50,16));r=34
    s.arc(vx,vy,r,45,90,.22)
    for deg,direction in ((45,-1),(135,1)):
        th=math.radians(deg);px=vx+r*math.cos(th);py=vy-r*math.sin(th)
        s.arrow(px,py,-direction*math.sin(th),-direction*math.cos(th))
    s.text(vx,vy-r-2,'90°±0,5°' if mutation!='wrong_angle' else '92°±0,5°',3.5)
    # V flanks distinct Ra leaders, one label each addresses the physical slope.
    rough_lead(s,front((35,31)),(132,36),'3,2' if mutation=='wrong_ra' else '1,6')
    rough_lead(s,front((65,31)),(174,36),'1,6')
    # left V axis position and apex height on A-A, both from base.
    X=lambda y:335+2*y
    s.hd(X(0),X(50),132,Z(0),Z(16),'50±0,1')
    s.vd(322,Z(16),Z(0),X(50),X(0),'16±0,1')
    # A-A cuts at transverse relief; rear full-height shoulders visible but unhatched.
    s.vd(552,Z(26),Z(0),X(78),X(100),'26±0,1' if mutation!='wrong_relief_height' else '25±0,1')
    # Perpendicularity at left external vertical wall: short leader, frame clear of main and A-A.
    s.frame(285,57,'0,05',(X(22),Z(20)),(325,62),kind='perp')
    # Bottom Ra individually on the actual A-A underside; default roughness top-right.
    rough_lead(s,A((90,0)),(526,129),'3,2')
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
    # Top view: direct coordinate dimensions and real center lines for four counterbored holes.
    for n,(x,y) in enumerate(R['mounts']['centers_xy'],1):
        xx,yy=top((y,-x));s.center((xx-19,yy),(xx+19,yy),anchors=[(xx,yy)])
        s.center((xx,yy-19),(xx,yy+19),anchors=[(xx,yy)])
        dx=-1 if y==11 else 1
        tip=(xx+dx*15/math.sqrt(2),yy-15/math.sqrt(2));bend=(xx+dx*13,yy-22);end=(xx+dx*19,yy-22)
        s.leader(tip,bend,end,str(n),3.7)
    # trace A through x=50, look from +X, and B through y=11 look from -Y.
    for x in (45,259):mark(s,x,T(50),'А','h',1 if mutation=='reverse_cut_arrow' else -1,label_size=4.2 if mutation=="small_image_labels" else 7)
    # B trace at left mounting row; labels displaced beyond plan.
    for y in (138,358):mark(s,F(11),y,'Б','v',1,label_size=4.2 if mutation=="small_image_labels" else 7)
    s.vd(33,T(0),T(100),F(0),F(0),'100±0,2')
    # Transverse relief coordinates from end and width.
    s.vd(275,T(0),T(46),F(100),F(78),'46±0,1')
    s.vd(285,T(46),T(54),F(78),F(78),'8±0,1')
    # B-B through both left counterbores. Full HLR includes far prism, not hatched.
    xb=lambda x:335+2*x;zb=lambda z:263-2*z
    for x in (18,82):s.center((xb(x),zb(12)-5),(xb(x),zb(0)+7))
    # One full group callout for each common diameter/depth and entrance side.
    s.hd(xb(18-4.25),xb(18+4.25),279,zb(.6),zb(.6),'⌀8,5',dev(.1))
    s.text(xb(18),287,'4 отв. сквозные',3.3)
    # Counterbore direct dimension against actual walls within the right 
    # counterbore at z=8.5; its datum is the base upper surface at z=12.
    yy=229;l,r=xb(82-7.5),xb(82+7.5)
    s.hd(l,r,yy,zb(12),zb(12),'⌀15',dev(.2 if mutation!='wrong_counterbore_fit' else .3))
    s.vd(552,zb(12),zb(7),r,r,'5±0,1')
    s.text(505,218,'4 цековки',3.3)
    # Shown exit chamfer: use a real axial-size witness with exterior arrows
    # (not a single leader reserved for an unshown small chamfer).
    cx=495;y0,y1=zb(.6),zb(0)
    s.line((xb(82-4.25),y0),(cx+2,y0),.22)
    s.line((xb(82-4.85),y1),(cx+2,y1),.22)
    s.line((cx,y0-6),(cx,y1+12),.22)
    s.arrow(cx,y0,0,1);s.arrow(cx,y1,0,-1)
    s.line((cx,y1+12),(550,y1+12),.22)
    s.text(523,y1+10,'0,6±0,1×45°',3.5)
    s.text(523,y1+18,'4 фаски' if mutation!='wrong_chamfer_count' else '2 фаски',3.3)
    s.text(335,299,'Глубина цековок от верхней плоскости основания.',3.3,False)
    s.text(335,306,'Фаски на выходе всех четырёх отверстий.',3.3,False)
    # Address each hole with coordinates from the top and left edges of the plan.
    s.text(146,368,'Координаты центров отверстий на виде сверху',3.5)
    cols=[26,65,166,266];ys=[371,378,385,392,399,406]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','От верхнего торца ±0,1','От левого торца ±0,1'),('1','18','11'),('2','82','11'),('3','18','89'),('4','82' if mutation!='wrong_table' else '18','89')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+5.5,v,3.2)
    if mutation=='old_tt_header':s.text(405,310,'Технические требования',4.2,False)
    for yy,txt in [(321,'1. Общие допуски по ГОСТ 30893.1-2002 - m.'),(329,'2. Заусенцы удалить.'),(337,'3. Учебное задание. Не для производства.')]:
        s.text(27 if mutation=="tt_left" else 405,yy if mutation!="tt_left" else yy+64,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Опора призматическая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0067.step',ROOT/'SPURV-0067.pdf')
