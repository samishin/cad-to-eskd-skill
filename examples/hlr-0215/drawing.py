"""A1 drawing with actual oblique section planes and addressable slot geometry."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
NAME=R['name']
def F(p):return (75+2*p[0],176-2*p[1])
def T(p):return (75+2*p[0],430-2*p[1])
def A(p):return (540+2*p[0],112-2*p[1])
def B(p):return (530+2*p[0],220-2*p[1])
def C(p):return (530+2*p[0],328-2*p[1])
def D(p):return (530+2*p[0],436-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,*,omit=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not omit:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    outline(s,g['full'],fn)
def bounds_trace(center,angle,pad=5):
    u=(math.cos(math.radians(angle)),math.sin(math.radians(angle)));pts=[]
    for i,hi in ((0,120),(1,80)):
        if abs(u[i])<1e-8:continue
        for b in (0,hi):
            t=(b-center[i])/u[i];j=1-i
            if -1e-7<=center[j]+t*u[j]<=(80 if j else 120)+1e-7:pts.append(t)
    lo,hi=min(pts)-pad,max(pts)+pad
    return tuple(T((center[0]+t*u[0],center[1]+t*u[1])) for t in (lo,hi))
def mark(s,center,angle,label,reverse=False):
    theta=math.radians(angle);u=(math.cos(theta),-math.sin(theta));v=(-math.sin(theta),-math.cos(theta))
    if reverse:v=(-v[0],-v[1])
    for side,(x,y) in zip((-1,1),bounds_trace(center,angle)):
        s.line((x-3*u[0],y-3*u[1]),(x+3*u[0],y+3*u[1]),.8)
        s.line((x-9*v[0],y-9*v[1]),(x,y),.22);s.arrow(x,y,*v)
        s.text(x-13*v[0]+side*12*u[0],y-13*v[1]+side*12*u[1]+3,label,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def crosshair(s,c,r):
    x,y=c
    s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def slotaxis(s,c,theta,width):
    u=(math.cos(math.radians(theta)),-math.sin(math.radians(theta)));v=(-u[1],u[0]);x,y=T(c)
    l=2*(14+width/2)+4
    s.center((x-l*u[0],y-l*u[1]),(x+l*u[0],y+l*u[1]),anchors=[(x,y),(x-28*u[0],y-28*u[1]),(x+28*u[0],y+28*u[1])])
    s.center((x-(width+4)*v[0],y-(width+4)*v[1]),(x+(width+4)*v[0],y+(width+4)*v[1]),anchors=[(x,y)])
def cap_tip(c,theta,t,r):
    a=math.radians(theta);return T((c[0]+t*(14+r)*math.cos(a),c[1]+t*(14+r)*math.sin(a)))
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c,d=views(solid)
    s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T)
    section(s,a,A,omit=mutation=='no_hatch_A');section(s,b,B,omit=mutation=='no_hatch_B')
    section(s,c,C);section(s,d,D,omit=mutation=='no_hatch_D')
    for x,y,label in ((540,25,'А–А'),(530,133,'Б–Б'),(530,241,'В–В'),(530,349,'Г–Г')):
        s.text(x,y,label if mutation!='wrong_section_name' or label!='А–А' else 'Б–Б',7 if mutation!='small_section' or label!='В–В' else 3.5)
    mark(s,(32,35),30,'А',reverse=mutation=='reverse_A');mark(s,(90,26),55,'Б')
    mark(s,(32,35),120,'В');mark(s,(41.5,67.5),math.degrees(math.atan2(-1,39)),'Г')
    # Overall dimensions in the front and first-angle plan.
    s.hd(75,315,195,176,176,'120±0,2' if mutation!='wrong_length' else '121±0,2')
    s.vd(43,120,176,75,75,'28±0,2')
    s.vd(38,270,430,75,75,'80±0,2')
    # Traceable slot axes and actual end-cap contour addresses.
    slotaxis(s,(32,35),30,14);slotaxis(s,(90,26),-35,12)
    crosshair(s,T((22,68)),8);crosshair(s,T((61,67)),18)
    s.leader(cap_tip((32,35),30,-1,7),(62,390),(47,390),'П2' if mutation=='swap_slot' else 'П1')
    s.leader(cap_tip((90,26),-35,1,6),(333,413),(354,413),'П1' if mutation=='swap_slot' else 'П2')
    p1=T((22-4/math.sqrt(2),68+4/math.sqrt(2)))
    p2=T((61+9/math.sqrt(2),67+9/math.sqrt(2)))
    s.leader(p1,(111,249),(94,249),'О1')
    s.leader(p2,(226,249),(250,249),'О2' if mutation!='wrong_hole_id' else 'О1')
    for x in (530-math.sqrt(1522),530+math.sqrt(1522)):
        s.center((x,373),(x,443))
    # Nested slot floor signs in A-A; P2 floor in B-B. All remaining surfaces have Ra6.3.
    rough(s,A((-19.5,20)),(510,46),'3,2' if mutation!='wrong_outer_ra' else '1,6')
    draw_symbol(s,A((0,14)),value='Ra '+('1,6' if mutation!='wrong_inner_ra' else '3,2'))
    rough(s,B((0,18)),(537,154),'3,2' if mutation!='wrong_slot2_ra' else '1,6')
    # C-C cross-section through true nested capsule centre. External width with 18 mm clearance,
    # inner width dimension inside the upper void, with actual extension starts on the shelf.
    for x in (516,544):s.line((x,272),(x,252),.22)
    s.line((516,254),(544,254),.22);s.arrow(516,254,-1,0);s.arrow(544,254,1,0)
    s.dtext(530,251.9,'14' if mutation!='wrong_outer_width' else '13',dev=('+0,10','-0,05' if mutation!='wrong_asymmetric_tolerance' else '-0,10'))
    s.hd(522,538,282,288,288,'8±0,1' if mutation!='wrong_inner_width' else '9±0,1')
    # Slot center coordinates and depths are independently specified in the table;
    # width of P2 in table; P1 widths are defined only on C-C.
    s.text(187,463,'Пазы',4.2)
    cols=(35,65,112,159,209,259,300,340,380)
    rows=[('Поз.','X, мм','Y, мм','Угол','C, мм','Ширина','Глуб. 1','Глуб. 2'),
          ('П1','32±0,1','35±0,1',"+30°±30'",'28±0,1','см. В–В','8±0,1','14±0,1'),
          ('П2','90±0,1','26±0,1',"-35°±30'",'28±0,1','12±0,1','10±0,1','—')]
    if mutation=='wrong_angle':rows[2]=('П2','90±0,1','26±0,1',"-30°±30'",'28±0,1','12±0,1','10±0,1','—')
    if mutation=='wrong_center_spacing':rows[1]=('П1','32±0,1','35±0,1',"+30°±30'",'27±0,1','см. В–В','8±0,1','14±0,1')
    if mutation=='wrong_nested_depth':rows[1]=('П1','32±0,1','35±0,1',"+30°±30'",'28±0,1','см. В–В','8±0,1','13±0,1')
    for x in cols:s.line((x,468),(x,498),.35)
    for y in (468,478,488,498):s.line((35,y),(380,y),.35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,475+10*i,q,3.5)
    s.text(187,512,'Отверстия',4.2)
    cols2=(35,65,112,159,225,290,380)
    rows2=[('Поз.','X, мм','Y, мм','⌀, мм','Расточка','Глубина'),
           ('О1','22±0,1','68±0,1','8±0,1','—','—'),
           ('О2','61±0,1','67±0,1','10±0,1','⌀18±0,1','6±0,1')]
    if mutation=='wrong_counter_depth':rows2[2]=('О2','61±0,1','67±0,1','10±0,1','⌀18±0,1','7±0,1')
    for x in cols2:s.line((x,517),(x,547),.35)
    for y in (517,527,537,547):s.line((35,y),(380,y),.35)
    for i,row in enumerate(rows2):
        for j,q in enumerate(row):s.text((cols2[j]+cols2[j+1])/2,524+10*i,q,3.5)
    notes=['1. X, Y от левого и переднего торцов плана.',
           '    Для пазов координаты середины между центрами дуг; C — расстояние между центрами.',
           '    Угол от +X: плюс против часовой стрелки на плане.',
           '2. Концы пазов — полуокружности; радиус равен половине соответствующей ширины.',
           '    Глубина от верхней плоскости; для П1 глубины верхней и нижней ступеней.',
           '3. О1, О2 — сквозные отверстия; О2 с расточкой.',
           '4. Шероховатость остальных поверхностей — по общему знаку.',
           '5. Учебный лист. Не для производства.']
    for i,line in enumerate(notes):s.text(470 if mutation=='notes_left_of_titleblock' else 652,463+i*8,line,3.5,False)
    if mutation!='missing_general':
        general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0215.step',ROOT/'SPURV-0215.pdf')
