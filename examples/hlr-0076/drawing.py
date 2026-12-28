"""A2 educational cast housing. Hatch uses actual section loops and declared rib role."""
import math
import cadquery as cq
from geometry import ROOT,R,views,components,closed_loops,cut_projection
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from drawing_numbers import deviation_display
def dev(hi,lo):
    a=deviation_display(hi,lo);assert a['layout']=='stack';return a['upper'],a['lower']
def front(p):return (48+2*p[0],143-2*p[1])
def top(p):return (48+2*p[0],260-2*p[1])
def A(p):return (332+2*p[0],149-2*p[1])
def B(p):return (365+2*p[0],310-2*p[1])
def C(p):return (521+2*p[0],310-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def exposed_rib_loops():
    b,t,rr=components(R);result=[]
    for r in rr:
        exposed=r.cut(b).cut(t).clean()
        assert len(exposed.Solids())==1
        g=cut_projection(exposed,1,0,-1,(1,0,0))
        result.extend(closed_loops(g['section']))
    return result
def cut(s,g,fn,exclude=(),only=False,include_extra=()):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops+list(exclude):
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
    # The boundary of the declared unhatched rib area relative to the parent
    # bearing barrel/base is explicit only in the longitudinal cut.
    for row in exclude:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mark(s,x,y,t,direction,horizontal=True):
    if horizontal:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22)
        s.arrow(x,y,0,direction);s.text(x-3.8 if x<100 else x+5,y-direction*11,t,7)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22)
        s.arrow(x,y,direction,0);s.text(x-direction*14,y-3.5+(6 if y>300 else 0),t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0076','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7100 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_machined(s,x,y,v):
    s.rough(x,y,v);s.line((x-2.5,y-4),(x+4.5*4/7.8,y-4),.22)
def rough_lead(s,tip,end,v,mutation=None):
    if mutation=='old_ra_leader':
        bx,by=end;b=(bx-9,by);s.line(tip,b,.22);s.line(b,end,.22);rough_machined(s,*end,v);return
    # Address-specific clean zones. The two counterbore leaders approach
    # their material surfaces obliquely rather than nearly tangentially.
    if end==(342,90):center=(342,80);l=(333,80);r=(366,80);b=r
    elif end==(547,90):center=(521,80);l=(510,80);r=(545,80);b=l
    else:center=end;l=(536,330);r=(569,330);b=l
    t=tip if mutation!='wrong_ra_leader_address' else (tip[0],tip[1]-3)
    s.line(t,b,.22);s.line(l,r if mutation!='short_ra_shelf' else center,.22)
    dx,dy=t[0]-b[0],t[1]-b[1]
    m=math.hypot(dx,dy)
    if mutation!='missing_ra_arrows':s.arrow(*t,dx/m,dy/m)
    rough_machined(s,*center,v)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0076 - Корпус опоры с ребрами')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    cut(s,a,A,exclude=[] if mutation=='long_rib_hatched' else exposed_rib_loops());s.text(432,14,'А-А',7)
    cut(s,b,B,only=mutation=='B_section_only');s.text(365,177,'Б-Б',7)
    cut(s,c,C);s.text(521,177,'В-В',7)
    X=lambda x:48+2*x;Z=lambda z:143-2*z;T=lambda y:260-2*y
    s.hd(X(0),X(100),155,Z(0),Z(0),'100±0,2')
    s.hd(X(22),X(78),13,Z(61),Z(61),'56±0,1')
    s.vd(263,Z(62),Z(22),X(77),X(77),'⌀40±0,2')
    s.vd(263,Z(12),Z(0),X(100),X(100),'12±0,1')
    s.center((X(22)-6,Z(42)),(X(78)+6,Z(42)))
    s.vd(33,T(32),T(-32),X(0),X(0),'64±0,2')
    # Symmetric axis, four real mounting holes, individually drawn circles in HLR.
    s.center((X(0)-4,T(0)),(X(100)+4,T(0)))
    for xx in (12,88):
        for yy in (-22,22):
            cx,cy=top((xx,yy));s.center((cx-12,cy),(cx+12,cy),anchors=[(cx,cy)])
            s.center((cx,cy-12),(cx,cy+12),anchors=[(cx,cy)])
    tip=top((88+4/math.sqrt(2),22+4/math.sqrt(2)));bend=(239,183);end=(268,183)
    s.line(tip,bend,.22);s.line(bend,end,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    s.dtext(253.5,181.5,'4 отв. ⌀8',dev=dev(.2,0))
    # Cutting traces actual projection positions and observer directions.
    for xx in (43,255):mark(s,xx,T(0),'А',1 if mutation=='arrow_reversal' else -1)
    for yy in (190,330):
        mark(s,X(35),yy,'Б',-1,False);mark(s,X(66),yy,'В',1,False)
    # Longitudinal section. Draw actual bore and counterbore dimensions from wall.
    x=lambda q:332+2*q;z=lambda q:149-2*q
    for lo,hi in [(370,377),(389,425),(437,474),(485,494)]:s.center((lo,z(42)),(hi,z(42)))
    s.vd(316,z(42),z(0),x(22),x(0),'42±0,1')
    s.hd(x(22),x(32),19,z(58),z(56),'10±0,1')
    s.hd(x(70),x(78),19,z(57),z(58),'8±0,1')
    s.vd(385,z(56),z(28),x(22),x(22),'⌀28',dev(.1,0))
    s.vd(432,z(52),z(32),x(46),x(46),'⌀20',dev(.027 if mutation=='wrong_fit' else .021,0))
    s.vd(481,z(57),z(27),x(78),x(78),'⌀30',dev(.1,0))
    s.leader((x(22.5),z(61.5)),(366,31),(342,31),'2 фаски 1±0,1×45°',3)
    rough_lead(s,(x(24),z(28)),(342,90),'3,2',mutation)
    rough_machined(s,x(51 if mutation=='old_ra_crossing' else 56),z(32),'3,2' if mutation=='wrong_ra' else '1,6')
    rough_lead(s,(x(76),z(27)),(547,90),'3,2',mutation)
    # Rib identifiers anchored at their exposed sloping contours, no hatching.
    s.leader((x(14),z(19.5)),(354,101),(338,101),'Р1')
    s.leader((x(86),z(19.5)),(512,101),(537,101),'Р2')
    # Material section B and C reveals each confirmed rib width.
    for fn,cx,w in [(B,365,8),(C,521,10)]:
        cy=310-2*42
        s.center((cx-45,cy),(cx+45,cy),anchors=[(cx,cy)])
        s.center((cx,310-124-5),(cx,cy+45),anchors=[(cx,cy)])
        s.hd(cx-w,cx+w,317,310-2*12,310-2*12,f'{w if mutation!="wrong_rib_width" or w==10 else 9}±0,1')
    # Base datum A is attached to actual underside, general Ra on drawing upper right.
    dx,dy=406,310
    s.poly([(dx,dy+3.1),(dx-1.7,dy),(dx+1.7,dy)] if mutation!='old_datum_tip' else [(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)],fill=1)
    s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'А',3.5)
    rough_lead(s,(550,310),(545,330),'3,2',mutation)
    general_finish(s,tip=(524, 22),bracket_tip=(574, 20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 12,5',brackets=(565, 586, 17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Coordinates from left and front edges; longitudinal web points completely specified.
    s.text(144,340,'Размеры по X от левого торца, мм',3.6)
    xs=[26,57,102,146,193,248];ys=[345,355,365,375]
    for v in xs:s.line((v,ys[0]),(v,ys[-1]),.22)
    for v in ys:s.line((xs[0],v),(xs[-1],v),.22)
    rows=[('Ребро','X нач.','X кон.','X верш.','Z верш.'),('Р1','6±0,1','45±0,1','22±0,1','27±0,1'),('Р2','55±0,1','94±0,1','78±0,1','27±0,1')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j]+7,v,3.2)
    # Technical requirements explicit; cast allowance etc not supplied.
    for yy,txt in [(326,'1. Неуказанные отклонения: линейных ±0,2 мм, углов ±1°.'),(332,'2. Ось ⌀20 параллельна базе А с допуском 0,05 мм.'),(338,'3. X левого торца стакана 22±0,1. Ось стакана и ребра по центру ширины.'),(344,'4. Центры: X 12 и 88; Y 10 и 54 от переднего торца; откл. ±0,1.'),(350,'5. Припуски, уклоны, радиусы отливки не утверждены.'),(356,'6. Не для производства.')]:
        s.text(420,yy,txt,3.1,False)
    s.text(27,386,'Р1, Р2: продольный разрез без штриховки ребра.',3.3,False)
    s.text(27,394,'Б-Б, В-В: поперечный разрез ребра.',3.3,False)
    s.text(27,402,'Учебное задание.',3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Корпус опоры с ребрами',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0076.step',ROOT/'SPURV-0076.pdf')
