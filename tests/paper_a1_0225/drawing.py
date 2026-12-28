"""One A1: two projections, true full cuts, two exact enlarged CAD details."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
def F(p):return (65+2*p[0],180-2*p[1])
def T(p):return (65+2*p[0],405-2*p[1])
def A(p):return (440+2*p[0],180-2*p[1])
def B(p):return (650+2*p[0],340-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,omit=False,only=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not omit:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    if only:
        for row in g['section']:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),s.thin);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),s.thin);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def crosshair(s,c,r):
    x,y=c;s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def shortvd(s,x,a,b,xa,xb,t):
    for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),s.thin)
    s.line((x,a-5),(x,b+5),s.thin);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,(a+b)/2,t,True)
def clip_circle(a,b,c,r):
    dx=b[0]-a[0];dy=b[1]-a[1];qx=a[0]-c[0];qy=a[1]-c[1]
    aa=dx*dx+dy*dy
    if aa<1e-14:return None
    bb=2*(qx*dx+qy*dy);cc=qx*qx+qy*qy-r*r
    dt=bb*bb-4*aa*cc
    if dt<=0:return None
    lo=max(0,(-bb-math.sqrt(dt))/(2*aa));hi=min(1,(-bb+math.sqrt(dt))/(2*aa))
    if hi-lo<1e-8:return None
    return ((a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy))
def detail(s,g,c,origin,scale=10):
    def fn(p):return (origin[0]+scale*(p[0]-c[0]),origin[1]-scale*(p[1]-c[1]))
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            cr=clip_circle(a,b,c,3.5)
            if cr:s.line(fn(cr[0]),fn(cr[1]),.6)
def render(step,pdf,mutation=None,*,paper_mode=False,body=None):
    s=S(pdf,paper_mode=paper_mode);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,a,b=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);section(s,a,A,mutation=='no_hatch_A',mutation=='section_only_A');section(s,b,B,mutation=='no_hatch_B',mutation=='section_only_B')
    s.text(540,110,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7);s.text(590,270,'Б–Б',7)
    for x in (52,273):mark(s,x,345,'А',1 if mutation=='reverse_A' else -1)
    for y in (273,417):mark_side(s,113,y,'Б',1)
    s.hd(65,265,202,180,180,'100±0,2' if mutation!='wrong_length' else '101±0,2')
    s.vd(43,140,180,65,65,'20±0,2')
    s.vd(38,285,405,65,65,'60±0,2')
    rough(s,(155,180),(160,192),'3,2' if mutation!='wrong_bottom_ra' else '1,6')
    # The lobe axes are true circular centres, not the narrow channel itself.
    s.center((78,345),(168,345),anchors=[(113,345)])
    s.center((176,345),(235,345),anchors=[(213,345)])
    s.center((113,308),(113,382),anchors=[(113,345)])
    s.center((213,325),(213,365),anchors=[(213,345)])
    # Centres and depth dimensioned on the actual centre cuts, away from cutting traces.
    s.center((488,132),(488,188),anchors=[(488,180)])
    s.center((588,132),(588,188),anchors=[(588,180)])
    for x,y0 in ((440,180),(488,188),(588,188)):s.line((x,y0),(x,220),s.thin)
    for x0,x1,w in ((440,488,'24±0,1' if mutation!='wrong_left_center' else '25±0,1'),(488,588,'50±0,1' if mutation!='wrong_spacing' else '51±0,1')):
        s.line((x0,218),(x1,218),s.thin);s.arrow(x0,218,-1,0);s.arrow(x1,218,1,0);s.dtext((x0+x1)/2,216.4,w)
    shortvd(s,418,140,150,456,456,'5±0,1' if mutation!='wrong_step_depth' else '6±0,1')
    s.center((590,292),(590,348),anchors=[(590,340)])
    s.hd(590,650,358,348,340,'30±0,1')
    # Neck width and actual lobe arcs; radius text is not on an axis.
    s.line((175,337),(175,353),s.thin);s.arrow(175,337,0,-1);s.arrow(175,353,0,1);s.dtext(173.2,345,'8±0,1' if mutation!='wrong_neck' else '9±0,1',True)
    q=32/math.sqrt(2);s.leader((113-q,345-q),(68,300),(43,300),'R16±0,1' if mutation!='wrong_upper_radius' else 'R17±0,1')
    th=math.radians(210);yy=345+52/math.sqrt(3);s.leader((113+24*math.cos(th),345-24*math.sin(th)),(61,yy),(43,yy),'R12±0,1')
    q=16/math.sqrt(2);s.leader((213+q,345+q),(247,379),(265,379),'R8±0,1' if mutation!='wrong_right_radius' else 'R9±0,1')
    # Explicitly address mounting holes and actual stepped cavity surfaces.
    crosshair(s,(85,385),6);crosshair(s,(245,305),6)
    q=6/math.sqrt(2);s.leader((85-q,385+q),(63,402),(45,402),'О1' if mutation!='swap_hole_id' else 'О2')
    s.leader((245+q,305-q),(275,273),(298,273),'О2')
    rough(s,(604,160),(660,200),'1,6' if mutation!='wrong_wall_ra' else '3,2')
    rough(s,(618,310),(665,285),'3,2')
    # Enlarged local views: equal source/target model scope, from actual top HLR.
    ul=math.sqrt((16+.8)**2-(4+.8)**2);ur=math.sqrt((8+1.2)**2-(4+1.2)**2)
    cl=(24+ul,30+4+.8);cr=(74-ur,30+4+1.2)
    for j,c,letter,bend,end in [(0,cl,'В',(145,310),(129,310)),(1,cr,'Г',(208,310),(225,310))]:
        x,y=T(c);s.circle(x+(2 if mutation=='wrong_source_circle' and j==0 else 0),y,7,s.thin)
        s.line((x,y-7),bend,s.thin);s.line(bend,end,s.thin);s.text((bend[0]+end[0])/2,bend[1]-1.5,'Г' if mutation=='swap_detail_label' and j==0 else letter,7 if mutation!='small_detail_label' else 3.5)
    s.text(420,360,'В (10:1)' if mutation!='wrong_scale_caption' else 'В (5:1)',7)
    s.text(700,360,'Г (10:1)',7)
    for j,c,orig in [(0,cl,(420,405)),(1,cr,(700,405))]:
        if not (mutation=='missing_detail' and j==0):detail(s,t,c,orig,8 if mutation=='wrong_detail_scale' and j==0 else 10)
    # Radial detail lines are exactly directed through true fillet centres.
    theta=math.atan2(4+.8,ul);ang=5*math.pi/4+theta/2
    ux,uy=math.cos(ang),-math.sin(ang);tip=(420+8*ux,405+8*uy);bend=(420-35*ux,405-35*uy)
    s.leader(tip,bend,(bend[0]+35,bend[1]),'4 R0,8±0,05' if mutation!='wrong_left_blend_radius' else '4 R0,9±0,05')
    theta=math.atan2(4+1.2,ur);ang=-math.pi/4-theta/2
    ux,uy=math.cos(ang),-math.sin(ang);tip=(700+12*ux,405+12*uy);bend=(700-35*ux,405-35*uy)
    s.leader(tip,bend,(bend[0]-35,bend[1]),'2 R1,2±0,05' if mutation!='wrong_right_blend_radius' else '2 R1,3±0,05')
    cols=(55,100,155,210,270);yy=480
    s.text(162,474,'Размеры отверстий',4.2)
    rows=[('Поз.','X, мм','Y, мм','⌀, мм'),('О1','10±0,1','10±0,1','6±0,1'),('О2','90±0,1','50±0,1','6±0,1')]
    if mutation=='wrong_hole_coordinate':rows[2]=('О2','91±0,1','50±0,1','6±0,1')
    for x in cols:s.line((x,yy),(x,yy+30),.30 if paper_mode else .35)
    for j in range(4):s.line((55,yy+j*10),(270,yy+j*10),.30 if paper_mode else .35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+7+10*i,q,3.5)
    notes=['1. Координаты отверстий от левого и переднего торцов.',
           '2. Составной проём и О1, О2 сквозные.',
           '3. Левые переходы R0,8 на обоих уровнях, по 2.',
           '    Правые переходы R1,2 — сквозные, 2 шт.',
           '    Все переходы касательны к дугам и прямым.',
           '4. Ra 1,6 — все вертикальные стенки составного проёма.',
           '    Ra 3,2 — цилиндрические стенки отверстий О1 и О2.',
           '5. Остальные поверхности — по общему Ra.',
           '6. Учебный лист. Не для производства.']
    if mutation=='wrong_tangent_note':notes[4]='    Все переходы не касательны к дугам и прямым.'
    for i,line in enumerate(notes):s.text(652,455+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=paper_mode)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0225.step',ROOT/'SPURV-0225.pdf')
