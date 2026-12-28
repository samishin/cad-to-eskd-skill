"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (150+2*p[0],79-2*p[1])
def top(p):return (150+2*p[0],160-2*p[1])
def A(p):return (455+2*p[0],120-2*p[1])
def B(p):return (455+2*p[0],205-2*p[1])
def C(p):return (455+2*p[0],290-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0176','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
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
def section_only(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in closed_loops(g['section']):
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)

def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0176 - Пластина присоединительная')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch');cut(s,c,C,mutation=='no_C_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(455,44,'А-А',label);s.text(455,151,'Б-Б',label);s.text(455,236,'В-В',label)
    s.hd(60,240,23,43,43,'90±0,2')
    s.vd(38,43,79,60,60,'18±0,2')
    s.vd(38,92,228,60,60,'68±0,2')
    s.leader(top((39,28)),(265,95),(296,95),'12×45°' if mutation!='wrong_corner' else '11×45°')
    s.center((54,160),(246,160),anchors=[top((-8,0))])
    s.center((134,105),(134,215),anchors=[top((-8,0))])
    for q in R['holes']:
        x,y=q['center_xy'];r=q['sink_d']/2;cx,cy=top((x,y))
        s.center((cx-2*r-5,cy),(cx+2*r+5,cy),anchors=[(cx,cy)])
        s.center((cx,cy-2*r-5),(cx,cy+2*r+5),anchors=[(cx,cy)])
    # Plan hole IDs are unique addresses, not duplicate dimensions.
    for q,bend,end in [(R['holes'][0],(252,185),(280,185)),(R['holes'][1],(250,113),(278,113)),(R['holes'][2],(72,250),(100,250))]:
        x,y=q['center_xy'];r=q['sink_d']/2;sign=-1 if q['id']=='К3' else 1
        tip=top((x+sign*r/math.sqrt(2),y-r/math.sqrt(2) if q['id']=='К3' else y+r/math.sqrt(2)))
        s.leader(tip,bend,end,'К3' if mutation=='wrong_h1_id' and q['id']=='К1' else q['id'])
    # Three actual cutting planes: A and B toward +Y; C toward -Y and xdir -X.
    for x in (52,248):
        mark(s,x,160,'А',-1 if mutation!='reverse_A' else 1,True,label)
        mark(s,x,206,'Б',-1,True,label)
        mark(s,x,126,'В',1,True,label)
    # Nested recess profile in actual longitudinal section.
    s.hd(395,483,55,84,84,'⌀44±0,1' if mutation!='wrong_step_d' else '⌀45±0,1')
    s.center((439,60),(439,118),anchors=[A((-8,9)),A((-8,14))])
    s.line((410,92),(451,92),.22);s.line((439,102),(451,102),.22);s.line((449,71),(449,107),.22)
    s.arrow(449,92,0,1);s.arrow(449,102,0,-1)
    s.line((449,71),(469,71),.22);s.text(459,69,'5±0,1' if mutation!='wrong_sphere_depth' else '6±0,1')
    # Step depth measured from top plane to actual annular floor, outside right side.
    s.line((483,92),(558,92),.22);s.line((545,84),(558,84),.22)
    s.line((556,78),(556,98),.22);s.arrow(556,84,0,1);s.arrow(556,92,0,-1)
    s.line((556,78),(578,78),.22);s.text(567,76,'4±0,1' if mutation!='wrong_step_depth' else '5±0,1')
    tip=A((2,27-math.sqrt(18**2-10**2)))
    s.leader(tip,(499,63),(537,63),'Сфера R18±0,1' if mutation!='wrong_sphere_r' else 'Сфера R19±0,1')
    rough_lead(s,A((-14,27-math.sqrt(18**2-6**2))),(366,63),'1,6' if mutation!='wrong_sphere_ra' else '3,2')
    rough_lead(s,A((-26,14)),(366,82),'3,2' if mutation!='wrong_step_ra' else '1,6')
    # Cone identities also appear on real axial sections through their centers.
    for fn,x,idv,yy,sign in [(B,30,'К1',162,1),(B,-33,'К3',162,-1),(C,-28,'К2',247,1)]:
        cx,cy=fn((x,0));s.center((cx,yy-3),(cx,cy+5),anchors=[(cx,cy)])
        s.text(cx+sign*10,yy,idv)
    # Independent center addresses, diameters and cone angles; derived depths not repeated.
    s.text(30,320,'Координаты и размеры отверстий, мм',3.5,False)
    cols=[30,62,107,152,197,245,299,350];ys=[325,337,349,361,373]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Элем.','X±0,1','Y±0,1','⌀ скв.','⌀ зенк.','Угол','Разрез'),('К1','75','-23','6±0,1','14±0,1','90°±1°','Б-Б'),('К2','73','17','8±0,1','18±0,1','90°±1°','В-В'),('К3','12','-23','5±0,1','11±0,1','120°±1°','Б-Б')]
    if mutation=='wrong_h1_d':rows[1]=('К1','75','-23','7±0,1','14±0,1','90°±1°','Б-Б')
    if mutation=='wrong_h2_sink':rows[2]=('К2','73','17','8±0,1','19±0,1','90°±1°','В-В')
    if mutation=='wrong_h3_angle':rows[3]=('К3','12','-23','5±0,1','11±0,1','90°±1°','Б-Б')
    if mutation=='wrong_h1_x':rows[1]=('К1','76','-23','6±0,1','14±0,1','90°±1°','Б-Б')
    if mutation=='wrong_h2_y':rows[2]=('К2','73','18','8±0,1','18±0,1','90°±1°','В-В')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+8,v,3.3)
    s.text(30,386,'Центр ступени и сферы: X=37±0,1; Y=0±0,1' if mutation!='wrong_seat_x' else 'Центр ступени и сферы: X=38±0,1; Y=0±0,1',3.5,False)
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. X вправо от левого края на виде сверху.'),(328,'   Y вверх от осевой линии А-А.'),(334,'3. Глубина сферы от плоскости дна ступени.'),(340,'4. Зенковки со стороны ступени.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Пластина присоединительная',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0176.step',ROOT/'SPURV-0176.pdf')
