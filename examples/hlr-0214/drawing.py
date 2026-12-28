"""A1, orthogonal projections and three genuine BRep cut projections."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
NAME=R['name']
def F(p):return (65+2*p[0],176-2*p[1])
def T(p):return (65+2*p[0],425-2*p[1])
def A(p):return (390+2*p[0],176-2*p[1])
def B(p):return (380+2*p[0],350-2*p[1])
def C(p):return (650+2*p[0],350-2*p[1])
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
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*13,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def crosshair(s,c,r):
    x,y=c
    s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def center_vertical(s,x,y0,y1):
    s.center((x,y0),(x,y1))
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T)
    section(s,a,A,omit=mutation=='no_hatch_A')
    section(s,b,B,omit=mutation=='no_hatch_B')
    section(s,c,C)
    s.text(490,55,'А–А' if mutation!='wrong_section_name' else 'Б–Б',7)
    s.text(450,228,'Б–Б',7);s.text(720,228,'В–В',7 if mutation!='small_section' else 3.5)
    # First-angle front and top projection, cut indicators.
    for x in (52,278):mark(s,x,T((0,54))[1],'А',1 if mutation=='reverse_A' else -1)
    for y in (274,434):
        mark_side(s,T((65,0))[0],y,'Б',-1)
        mark_side(s,T((35,0))[0],y,'В',-1)
    # Main overall dimensions; no dependency chain.
    s.hd(65,265,195,176,176,'100±0,2' if mutation!='wrong_length' else '101±0,2')
    s.vd(38,100,176,65,65,'38±0,2')
    s.vd(35,285,425,65,65,'70±0,2')
    # Two distinct top grooves: offsets, width and the terminal tangent-circle center.
    s.hd(65,175,454,425,425,'55±0,1' if mutation!='cross_x' else '54±0,1')
    s.hd(175,215,454,425,425,'20±0,1' if mutation!='cross_width' else '21±0,1')
    s.vd(288,385,425,265,265,'20±0,1')
    s.vd(288,353,385,265,265,'16±0,1' if mutation!='long_width' else '15±0,1')
    # The terminal semicircle centre is not a physical edge: anchor the centre-line.
    s.center((195,302),(195,341),anchors=[(195,329)])
    s.center((169,329),(220,329),anchors=[(195,329)])
    s.vd(322,329,425,220,265,'48±0,1' if mutation!='end_center' else '47±0,1')
    rtip=T((65+10/math.sqrt(2),48+10/math.sqrt(2)))
    s.leader(rtip,(224,300),(249,300),'R10*' if mutation!='wrong_radius' else 'R11*')
    # Independent bores identified in plan, not inferred from order.
    crosshair(s,T((18,54)),18);crosshair(s,T((88,54)),8)
    p1=T((18-9/math.sqrt(2),54+9/math.sqrt(2)))
    p2=T((88+4/math.sqrt(2),54+4/math.sqrt(2)))
    s.leader(p1,(77,264),(55,264),'П2' if mutation=='swap_hole_id' else 'П1')
    s.leader(p2,(261,264),(282,264),'П1' if mutation=='swap_hole_id' else 'П2')
    # Hole axes through the actual cuts; roughness attached to respective walls.
    center_vertical(s,426,93,183);center_vertical(s,566,93,135)
    rough(s,A((9,34)),(426,88),'3,2')
    rough(s,A((13,9)),(434,206),'3,2')
    rough(s,A((84,32)),(568,88),'3,2' if mutation!='wrong_hole_ra' else '1,6')
    # True sections through the two groove axes. Local floor marks with tips on void boundary.
    s.vd(355,274,310,380,380,'18±0,1' if mutation!='wrong_cross_depth' else '17±0,1')
    s.vd(700,274,294,690,690,'10±0,1' if mutation!='wrong_long_depth' else '11±0,1')
    rough(s,B((28,20)),(448,254),'3,2' if mutation!='wrong_floor_ra' else '1,6')
    rough(s,C((33.5,28)),(717,254),'1,6')
    # Radius is fixed by the slot width and tangent semicircle; redundant reference dimension printed with *.
    # Bore table with dimensions tied to P1/P2.
    s.text(206,478,'Размеры отверстий',4.2)
    cols=(35,65,108,151,212,273,335)
    rows=[('Поз.','X, мм','Y, мм','⌀, мм','Расточка','Глубина'),
          ('П1','18±0,1','54±0,1','10±0,1','⌀18±0,1','8±0,1'),
          ('П2','88±0,1','54±0,1','8±0,1','—','12±0,1')]
    if mutation=='wrong_hole_depth':rows[2]=('П2','88±0,1','54±0,1','8±0,1','—','13±0,1')
    for x in cols:s.line((x,483),(x,513),.35)
    for y in (483,493,503,513):s.line((35,y),(335,y),.35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,490+10*i,q,3.5)
    # Approved educational requirements, explicitly excluding any release or hidden assumptions.
    notes=['1. Координаты X, Y от левого и переднего торцов плана.',
           '    Глубина от верхней плоскости. * Размер для справок.',
           '2. П1 — сквозное отверстие, глубина расточки по таблице.',
           '3. П2 — глухое; глубина цилиндрической части по таблице.',
           '    Угол при вершине конуса 118°±1°.' if mutation!='wrong_tip' else '    Угол при вершине конуса 116°±1°.',
           '4. Поперечный паз открыт с переднего торца; конец — полуокружность.',
           '5. Шероховатость всех остальных поверхностей — по общему знаку.',
           '6. Учебный лист. Не для производства.']
    for i,line in enumerate(notes):s.text(534 if mutation=="old_tt_left" else 652,458+i*8,line,3.5,False)
    if mutation!='missing_general':
        general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0214.step',ROOT/'SPURV-0214.pdf')
