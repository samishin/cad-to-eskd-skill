"""One A1: two projections, four actual cuts; direction-specific rib conventions."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
def F(p):return (65+2*p[0],175-2*p[1])
def T(p):return (65+2*p[0],430-2*p[1])
def A(p):return (780+2*p[0],176-2*p[1])
def B(p):return (550+2*p[0],455-2*p[1])
def C(p):return (540+2*p[0],355-2*p[1])
def D(p):return (65+2*p[0],555-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,*,clip_top=None):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if clip_top is not None:s.c.clipPath(s.path([(0,clip_top),(841,clip_top),(841,594),(0,594)]),stroke=0,fill=0)
    for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
    s.c.restoreState()
def section(s,g,fn,*,clip_top=None,only=False,omit=False):
    if not omit:hatching(s,g,fn,clip_top=clip_top)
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
def crosshair(s,c,r):
    x,y=c;s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,a,b,c,d=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T)
    # ГОСТ 2.305-2008 §9.6: cut planes parallel to the actual rib long axis.
    # Omit hatch only in the independently verified real rib volume above the base.
    section(s,a,A,clip_top=None if mutation=='long_hatched_A' else 152,omit=mutation=='unhatched_base_A')
    section(s,c,C,clip_top=None if mutation=='long_hatched_C' else 331)
    if mutation!='missing_root_A':s.line((596,152),(736,152),.6)
    if mutation!='missing_root_C':s.line((600,331),(740,331),.6)
    # ГОСТ 2.305-2008 §7.10: B and D have disconnected cutting loops.
    # Use genuine full cuts: rear connecting bridges are visible, not cut/hatch.
    section(s,b,B,clip_top=431 if mutation=='unhatched_transverse_ribs' else None,only=mutation=='section_only_B')
    section(s,d,D,only=mutation=='section_only_D')
    if mutation=='hatch_bridge_B':
        s.c.saveState();s.c.clipPath(s.path([(418,431),(522,431),(522,455),(418,455)]),stroke=0,fill=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    if mutation=='hatch_bridge_D':
        s.c.saveState();s.c.clipPath(s.path([(93,531),(277,531),(277,555),(93,555)]),stroke=0,fill=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    s.text(660,41,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7)
    s.text(468,368,'Б–Б',7);s.text(660,232,'В–В',7);s.text(185,492,'Г–Г',7)
    for x in (52,318):
        mark(s,x,416,'А',-1 if mutation=='reverse_A' else 1);mark(s,x,282,'В',-1);mark(s,x,326,'Г',-1)
    for y in (254,439):mark_side(s,185,y,'Б',1)
    # First-angle front and top projection, independent frame dimensions.
    s.hd(65,305,202,175,175,'120±0,2' if mutation!='wrong_length' else '121±0,2')
    s.vd(43,151,175,65,65,'12±0,2')
    s.vd(38,266,430,65,65,'82±0,2')
    s.hd(65,93,449,430,402,'14±0,1')
    s.hd(277,305,449,402,430,'14±0,1')
    rough(s,(155,175),(160,194),'3,2' if mutation!='wrong_bottom_ra' else '1,6')
    # A-A: physical X-origin on the right, real rib vertices leftwards.
    s.line((780,152),(780,66),.22)
    for x,y0,y,w in [(736,152,95,'22±0,1'),(700,116,86,'40±0,1'),(644,116,77,'68±0,1'),(596,152,68,'92±0,1' if mutation!='wrong_r1_end' else '93±0,1')]:
        s.line((x,y0),(x,y-2),.22);s.line((x,y),(780,y),.22);s.arrow(x,y,-1,0);s.arrow(780,y,1,0);s.dtext((x+780)/2,y-1.6,w)
    s.vd(805,116,152,700,780,'18±0,1' if mutation!='wrong_r1_height' else '19±0,1')
    rough(s,(760,152),(755,130),'1,6')
    s.text(660,190,'Р1',3.5)
    # C-C: same origin on the left, unequal rib profile.
    s.line((540,331),(540,257),.22)
    for x,y0,y,w in [(600,331,286,'30±0,1'),(636,307,277,'48±0,1'),(700,307,268,'80±0,1'),(740,331,259,'100±0,1' if mutation!='wrong_r2_end' else '101±0,1')]:
        s.line((x,y0),(x,y-2),.22);s.line((540,y),(x,y),.22);s.arrow(540,y,-1,0);s.arrow(x,y,1,0);s.dtext((540+x)/2,y-1.6,w)
    s.vd(805,307,331,700,780,'12±0,1' if mutation!='wrong_r2_height' else '13±0,1')
    s.text(660,369,'Р2',3.5)
    # B-B: both real cut rib sections hatched; widths and rail locations.
    s.hd(386,418,475,455,455,'16±0,1')
    s.hd(522,550,475,455,455,'14±0,1')
    for a0,b0,y0,yy,start,end,tx,w in [(396,408,407,390,391,413,402,'6±0,1' if mutation!='wrong_r2_width' else '7±0,1'),(532,540,395,379,507,545,520,'4±0,1' if mutation!='wrong_r1_width' else '5±0,1')]:
        s.line((a0,y0),(a0,yy-2),.22);s.line((b0,y0),(b0,yy-2),.22);s.line((start,yy),(end,yy),.22);s.arrow(a0,yy,1,0);s.arrow(b0,yy,-1,0);s.dtext(tx,yy-1.6,w)
    # The actual holes are on different bridges, not deduced from hidden lines.
    crosshair(s,(79,374),8);crosshair(s,(291,326),12)
    q=8/math.sqrt(2);s.leader((79+q,374-q),(108,345),(131,345),'О1' if mutation!='swap_hole_id' else 'О2')
    q=12/math.sqrt(2);s.leader((291-q,326-q),(258,294),(235,294),'О2')
    # D-D: actual counterbore shoulder, visible rear rib and connecting bridge unhatched.
    rough(s,(281,539),(312,570),'1,6' if mutation!='wrong_cb_ra' else '3,2')
    # A table binds independent coordinates, diameters and depth to hole IDs.
    cols=(350,380,420,460,505,555,610);yy=510
    s.text(480,504,'Размеры отверстий',4.2)
    rows=[('Поз.','X, мм','Y, мм','⌀, мм','Расточка','Глубина'),
          ('О1','7±0,1','28±0,1','8±0,1','—','—'),
          ('О2','113±0,1','52±0,1','8±0,1','⌀12±0,1','4±0,1')]
    if mutation=='wrong_cb_depth':rows[2]=('О2','113±0,1','52±0,1','8±0,1','⌀12±0,1','5±0,1')
    for x in cols:s.line((x,yy),(x,yy+30),.35)
    for j in range(4):s.line((350,yy+j*10),(610,yy+j*10),.35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+7+10*i,q,3.5)
    notes=['1. Координаты отверстий от левого и переднего торцов плана.',
           '2. Р1 и Р2 по серединам своих продольных полок.',
           '3. О1, О2 сквозные. Глубина расточки от верхнего торца.',
           '4. Ra 1,6 — вся верхняя плоскость основания.',
           '    Ra 3,2 — цилиндрические стенки Ø8 О1 и О2.',
           '5. Остальные поверхности — по общему Ra.',
           '6. Учебный лист. Не для производства.']
    if mutation=='wrong_hole_ra':notes[4]='    Ra 1,6 — цилиндрические стенки Ø8 О1 и О2.'
    for i,line in enumerate(notes):s.text(652,473+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0224.step',ROOT/'SPURV-0224.pdf')
