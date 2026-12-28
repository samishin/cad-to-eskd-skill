"""A1, two true orthogonal views, actual full A-A and separate removed B-B."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
from centerlines import draw_center
def F(p):return (65+2*p[0],150-2*p[1])
def T(p):return (65+2*p[0],355-2*p[1])
def A(p):return (468+2*p[0],130-2*p[1])
def B(p):return (530+2*p[0],345-2*p[1])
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
    for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
    s.c.restoreState()
def cut(s,g,fn,removed=False,omit_hatch=False):
    if not omit_hatch:hatching(s,g,fn)
    if removed:
        for line in g['section']:
            for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    # horizontal cut trace endpoints, arrows vertical
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
# Exact expected dimensions are independently addressed in check.py.
def diam(s,x,r,c,text):
    y0,y1=c-2*r,c+2*r
    s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-1.6,c,text,True)
def render(step,pdf,mutation=None,*,view_data=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    if view_data is None:body=cq.importers.importStep(str(step)).val();view_data=views(body)
    f,t,a,b=view_data;s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);cut(s,a,A,removed=mutation=='A_section_only',omit_hatch=mutation=='A_unhatched')
    cut(s,b,B,removed=mutation!='B_full_cut',omit_hatch=mutation=='B_unhatched')
    # First-angle top view beneath main view. The axial center line is broken
    # only at the actual vertical dimension text zones.
    dx=[(93,18,'⌀36±0,1'),(141,24,'⌀48±0,1'),(175,20,'⌀40±0,1'),(199,17,'⌀34±0,1'),(301,18,'⌀36±0,1'),(343,14,'⌀28±0,1')]
    draw_center(s,(60,150),(370,150),break_boxes=[(x-10,136,x+.6,164) for x,_,_ in dx])
    for i,(x,r,txt) in enumerate(dx):diam(s,x,r,150,'⌀42±0,1' if mutation=='wrong_outer_d' and i==2 else txt)
    draw_center(s,(60,355),(370,355))
    # Baseline dimensions from the left end: not cumulative chain tolerances.
    for x,y,z,tv in [(121,87,102,'28±0,1'),(161,74,102,'48±0,1'),(263,61,110,'99±0,1'),(313,48,114,'124±0,1')]:
        s.hd(65,x,y,114,z,tv)
    s.hd(65,365,35,114,122,'150±0,2' if mutation!='wrong_length' else '151±0,2')
    # Groove width short: arrows are external and the text is on the continuation.
    s.hd(65,193,235,186,184,'64±0,1' if mutation!='wrong_groove_x' else '65±0,1')
    s.line((193,184),(193,220),.22);s.line((205,184),(205,220),.22)
    s.line((188,218),(226,218),.22);s.arrow(193,218,1,0);s.arrow(205,218,-1,0)
    s.dtext(218,216.4,'6±0,1' if mutation!='wrong_groove_w' else '7±0,1')
    # A-A full longitudinal cut, physically containing rear edges; axial bore
    # dimensions on the correct inner contour. The counterbore depth is from ends.
    s.text(618,49,'А–А' if mutation!='wrong_A_label' else 'Б–Б',7)
    for x,r,txt in [(480,10,'⌀20±0,1'),(576,6,'⌀12±0,1'),(756,8,'⌀16±0,1')]:
        diam(s,x,r,130,'⌀14±0,1' if mutation=='wrong_axial_bore' and x==576 else txt)
    draw_center(s,(463,130),(773,130),break_boxes=[(x-10,116,x+.6,144) for x in (480,576,756)])
    s.hd(468,492,205,166,150,'12±0,1' if mutation!='wrong_left_depth' else '13±0,1')
    s.hd(744,768,205,146,158,'12±0,1')
    # Internal bore and selected OD Ra with explicit scope in TT.
    rough(s,(578,142),(570,224),'0,8' if mutation!='wrong_bore_ra' else '1,6')
    rough(s,(171,110),(184,92),'1,6' if mutation!='wrong_outer_ra' else '3,2')
    # Cut traces: A from the negative-Y side, B looks from +X toward -X.
    for x in (52,378):mark(s,x,355,'А',1 if mutation=='reverse_A' else -1)
    for y in (96,204):mark_side(s,287,y,'Б',-1)
    # P1 is on the upper surface, seen in top view. P2 is addressed in B-B.
    draw_center(s,(233,338),(233,372),anchors=[(233,355)])
    q=12/math.sqrt(2);s.leader((233+q,355+q),(254,420),(292,420),'О2' if mutation=='swap_port' else 'О1')
    s.text(530,286,'Б–Б',7)
    draw_center(s,(488,345),(572,345));draw_center(s,(530,303),(530,387))
    # Separate axis of eccentric port is physically at z=+3.
    draw_center(s,(540,339 if mutation!='wrong_port_axis' else 337),(573,339 if mutation!='wrong_port_axis' else 337))
    s.leader((555,333),(590,321),(622,321),'О2')
    # P1 floor is on the section. Its elevation is from the spindle axis, not
    # depth from the curved outside. Both ports connect to the axial bore.
    s.leader((628,100),(644,69),(676,69),'О1')
    # Distinct hole table: addressed location and diameter. Avoid duplicating
    # nominal dimensions already shown as graphical dimensions.
    cols=(430,461,505,547,595,650,702,754,812);yy=409
    s.text(620,402,'Радиальные отверстия',4.2)
    rows=[('Поз.','X, мм','Смещение','⌀, мм','Расточка','Дно','Вход','Выход'),
          ('О1','84±0,1','Y=0','8±0,1','⌀12±0,1','Z=15±0,1','+Z','Осевое'),
          ('О2','111±0,1','Z=3±0,1','6±0,1','—','—','+Y','Осевое')]
    if mutation=='wrong_p1_x':rows[1]=('О1','85±0,1','Y=0','8±0,1','⌀12±0,1','Z=15±0,1','+Z','Осевое')
    if mutation=='wrong_p1_floor':rows[1]=('О1','84±0,1','Y=0','8±0,1','⌀12±0,1','Z=16±0,1','+Z','Осевое')
    if mutation=='wrong_p2_z':rows[2]=('О2','111±0,1','Z=4±0,1','6±0,1','—','—','+Y','Осевое')
    for x in cols:s.line((x,yy),(x,yy+30),.35)
    for j in range(4):s.line((cols[0],yy+j*10),(cols[-1],yy+j*10),.35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+7+10*i,q,3.5)
    notes=['1. X — от левого торца, Y и Z — от оси шпинделя.',
           '    На плане +Y вверх, на главном виде +Z вверх.',
           '2. Дно расточки О1 — плоскость Z из таблицы.',
           '3. О1 и О2 сообщаются с осевым каналом.',
           '4. Ra 1,6 — оба цилиндрических пояска Ø40.',
           '    Ra 0,8 — стенка осевого канала Ø12.',
           '5. Остальные поверхности — по общему Ra.',
           '6. Учебный лист. Не для производства.']
    if mutation=='wrong_ra_scope':notes[4]='    Ra 0,8 — цилиндрическая расточка Ø20.'
    for i,line in enumerate(notes):s.text(652,473+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0228.step',ROOT/'SPURV-0228.pdf')
