"""A1, actual three views and two full sections from STEP. Educational only."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol
from centerlines import draw_center

def F(p):return (85+2*p[0],160-2*p[1])
def T(p):return (85+2*p[0],385-2*p[1])
def L(p):return (470+2*p[0],160-2*p[1])
def A(p):return (540+2*p[0],160-2*p[1])
def B(p):return (590+2*p[0],360-2*p[1])

def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def section(s,g,fn,omit=False,only=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not omit:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    if only:
        for row in g['section']:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def shortvd(s,x,a,b,xa,xb,t):
    for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a-5),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,(a+b)/2,t,True)
def vd(s,x,a,b,xa,xb,t):
    if b-a<25:shortvd(s,x,a,b,xa,xb,t)
    else:s.vd(x,a,b,xa,xb,t)
def hd(s,a,b,y,ya,yb,t):s.hd(a,b,y,ya,yb,t,short=(b-a<25))
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,l,a,b=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);outline(s,l,L);section(s,a,A,mutation=='no_hatch_A',mutation=='section_only_A');section(s,b,B,mutation=='no_hatch_B',mutation=='section_only_B')
    s.text(640,55,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7);s.text(654,253,'Б–Б',7)
    # Overall sizes, projectively linked front/plan/left views.
    hd(s,85,285,182,160,160,'100±0,2' if mutation!='wrong_length' else '101±0,2')
    vd(s,60,120,160,85,85,'20±0,2')
    vd(s,35,257,385,85,85,'64±0,2')
    # Plan footprints. All horizontal dimensions are separate pairs of
    # position margin and actual width of the corresponding pad.
    # P3 (upper left) x=8..26; P2 (upper right) x=68..90.
    hd(s,85,101,215,257,273,'8±0,1');hd(s,101,137,233,273,273,'18±0,1')
    hd(s,265,285,215,269,257,'10±0,1');hd(s,221,265,233,269,269,'22±0,1')
    # P1 bottom left x=10..32 and P4 bottom right x=74..94.
    hd(s,85,105,427,385,369,'10±0,1');hd(s,105,149,411,369,369,'22±0,1' if mutation!='wrong_wedge1_width' else '23±0,1')
    hd(s,273,285,427,365,385,'6±0,1');hd(s,233,273,411,365,365,'20±0,1')
    # Y limits, left margin and right margin. Heights in cuts separately.
    vd(s,48,369,385,105,85,'8±0,1');vd(s,64,329,369,105,105,'20±0,1')
    vd(s,48,257,273,85,101,'8±0,1');vd(s,64,273,305,101,101,'16±0,1')
    vd(s,307,365,385,273,285,'10±0,1');vd(s,323,337,365,273,273,'14±0,1')
    vd(s,307,257,269,285,265,'6±0,1');vd(s,323,269,313,265,265,'22±0,1' if mutation!='wrong_wedge2_width' else '21±0,1')
    # Spherical cavity centre in plan and position from front edge.
    c=T((50,25));r=2*math.sqrt(119)
    draw_center(s,(c[0]-r-5,c[1]),(c[0]+r+5,c[1]),anchors=[c]);draw_center(s,(c[0],c[1]-r-5),(c[0],c[1]+r+5),anchors=[c])
    vd(s,217,335,385,c[0]+r+5,217,'25±0,1' if mutation!='wrong_y_center' else '26±0,1')
    # Cutting traces A from front (observer -Y), B from right (observer +X).
    for x in (74,296):mark(s,x,335,'А',1 if mutation=='reverse_A' else -1)
    for y in (252,390):mark_side(s,245,y,'Б',1 if mutation=='reverse_B' else -1)
    # Actual wedge heights from flat base underside. A shows P1 slope; B shows P2 slope.
    vd(s,514,104,160,560,540,'28±0,1')
    vd(s,492,84,160,604,540,'38±0,1' if mutation!='wrong_top_P1' else '37±0,1')
    vd(s,743,306,360,662,718,'27±0,1')
    vd(s,765,278,360,706,718,'41±0,1' if mutation!='wrong_top_P2' else '40±0,1')
    # Flat pads: P3 from actual left view; P4 from full section B.
    vd(s,315,112,160,374,342,'24±0,1' if mutation!='wrong_P3_height' else '25±0,1')
    vd(s,566,308,360,610,590,'26±0,1')
    # Centre of the sphere: X from left end, Z from lower plane, radius onto true arc.
    c=A((50,25))
    draw_center(s,(c[0]-11,c[1]),(c[0]+11,c[1]),anchors=[c]);draw_center(s,(c[0],c[1]-12),(c[0],c[1]+9),anchors=[c])
    hd(s,540,c[0],186,160,134,'50±0,1' if mutation!='wrong_x_center' else '51±0,1')
    vd(s,783,c[1],160,c[0]+11,740,'25±0,1' if mutation!='wrong_z_center' else '24±0,1')
    # Radius line passes through the actual sphere centre in its great-circle cut.
    v=(-.80,.60);tip=(c[0]+24*v[0],c[1]+24*v[1]);bend=(c[0]-70*v[0],c[1]-70*v[1])
    s.leader(tip,bend,(bend[0]+54,bend[1]),'Сфера R12±0,1' if mutation!='wrong_radius' else 'Сфера R13±0,1')
    # Local surface finish: slopes and actual spherical section.
    rough(s,F((25,28+15*10/22)),(165,58),'3,2' if mutation!='wrong_rough_P1' else '1,6')
    rough(s,B((47,34)),(710,239),'1,6' if mutation!='wrong_rough_P2' else '3,2')
    draw_symbol(s,A((45.5,25-math.sqrt(144-4.5**2))), value='Ra 1,6' if mutation!='wrong_sphere_ra' else 'Ra 3,2')
    notes=['1. На А–А показана левая наклонная площадка и сечение сферической полости.',
           '2. На Б–Б показаны правая наклонная и передняя плоская площадки.',
           '3. Сферическая полость глухая.',
           '4. Остальные поверхности не нормированы.',
           '5. Материал, технология и назначение сопряжений не утверждены.',
           '6. Учебная геометрия. Не для производства.']
    for i,line in enumerate(notes):s.text(640,452+i*11,line,3.5,False)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0234.step',ROOT/'SPURV-0234.pdf')
