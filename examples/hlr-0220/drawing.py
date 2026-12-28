"""One A1: two projections, true orthogonal sections, address coordinate table."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
def F(p):return (105+2*p[0],175-2*p[1])
def T(p):return (105+2*p[0],340-2*p[1])
def A(p):return (445+2*p[0],175-2*p[1])
def B(p):return (720+2*p[0],350-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,omit=False):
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
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def crosshair(s,c,r):
    x,y=c;s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def shortvd(s,x,a,b,xa,xb,t):
    for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a-5),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,(a+b)/2,t,True)
def chamfer(s,a,b,ya,yb,yy,start,end,tx,label,mutation=None):
    if mutation=='legacy':s.leader(((a+b)/2,(ya+yb)/2),(start,yy),(end,yy),label);return
    dy=2 if yy>max(ya,yb) else -2
    s.line((a,ya),(a,yy+dy),.22);s.line((b,yb),(b,yy+dy),.22)
    s.line((start,yy),(end,yy),.22);s.arrow(a,yy,1,0);s.arrow(b,yy,-1,0);s.dtext(tx,yy-1.6,label)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,a,b=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T)
    section(s,a,A,mutation=='no_hatch_A');section(s,b,B,mutation=='no_hatch_B')
    s.text(521,71,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7);s.text(708,217,'Б–Б',7)
    for x in (56,307):mark(s,x,340,'А',1 if mutation=='reverse_section' else -1)
    for y in (286,370):mark_side(s,265,y,'Б',1)
    # First-angle front and top projection; overall dimensions derived from table/radius.
    s.vd(43,147,175,69,69,'14±0,2')
    s.hd(69,293,207,175,175,'112*')
    crosshair(s,(265,119),18)
    s.vd(320,119,175,287,293,'28±0,1' if mutation!='wrong_high_center' else '29±0,1')
    s.vd(342,91,175,265,293,'42*')
    r=28/math.sqrt(2);s.leader((265-r,119-r),(224,78),(196,78),'R14*')
    crosshair(s,(105,340),24);s.center((265,296),(265,360),anchors=[(265,340)])
    # Actual left semicircle and coordinate outline addresses.
    r=36/math.sqrt(2);s.leader((105-r,340-r),(60,295),(35,295),'R18*')
    ids=[('П1',(24,-18),(145,390),(126,390)),('П2',(44,-8),(190,373),(207,373)),('П3',(66,-6),(232,364),(249,364)),('П4',(94,-6),(310,364),(329,364)),('П5',(94,18),(310,291),(329,291)),('П6',(66,18),(238,288),(220,288)),('П7',(44,12),(195,299),(179,299)),('П8',(24,18),(149,284),(133,284))]
    for n,p,q,z in ids:s.leader(T(p),q,z,'П2' if mutation=='swap_vertex_label' and n=='П1' else n)
    # Compact orientation sketch beside plan; X,Y origin explicitly defined in TT.
    s.line((73,410),(103,410),.22);s.arrow(103,410,1,0);s.text(110,412,'X',3.5)
    s.line((73,410),(73,385),.22);s.arrow(73,385,0,-1);s.text(70,381,'Y',3.5)
    # A-A through low eye. Cylindrical diameter and counterbore address on actual walls.
    s.center((445,137),(445,156));s.center((445,166),(445,183))
    s.line((429,163),(461,163),.22);s.arrow(429,163,-1,0);s.arrow(461,163,1,0);s.dtext(445,161.4,'⌀16±0,05' if mutation!='wrong_low_d' else '⌀16±0,1')
    s.hd(421,469,130,147,147,'⌀24±0,1' if mutation!='wrong_low_cb_d' else '⌀25±0,1')
    shortvd(s,395,147,155,421,421,'4±0,1' if mutation!='wrong_low_depth' else '5±0,1')
    chamfer(s,427,429,175,173,198,402,434,414,'1×45°' if mutation!='wrong_low_chamfer' else '2×45°','legacy' if mutation=='legacy_chamfer' else None)
    rough(s,(461,157.5),(487,190),'1,6' if mutation!='wrong_low_ra' else '3,2')
    rough(s,(469,150),(485,118),'3,2')
    crosshair(s,(605,119),16)
    # B-B through high eye, which has a different bore direction and requirement.
    s.center((676,294),(706,294));s.center((716,294),(740,294))
    s.line((712,278),(712,310),.22);s.arrow(712,278,0,-1);s.arrow(712,310,0,1);s.dtext(710.2,294,'⌀16±0,1' if mutation!='wrong_high_d' else '⌀16±0,05',True)
    s.vd(660,272,316,684,684,'⌀22±0,1')
    chamfer(s,684,694,272,272,239,663,699,672,'5±0,1' if mutation!='wrong_high_depth' else '6±0,1')
    chamfer(s,730,732,278,276,239,725,766,751,'1×45°' if mutation!='wrong_high_chamfer' else '2×45°')
    rough(s,(722,310),(749,321),'3,2' if mutation!='wrong_high_ra' else '1,6')
    rough(s,(688,316),(700,365),'3,2')
    # Coordinates of actual top-view vertices. The same edge may have shared
    # ordinate in both endpoint records; no separate duplicate linear size.
    cols=(50,100,170,240);yy=435
    s.text(145,430,'Координаты контура',4.2)
    rows=[('Поз.','X, мм','Y, мм')]
    for n,x,y in R['plan_outline']['vertices']:
        if mutation=='wrong_vertex_value' and n=='П7':y=13
        rows.append((n,f'{x}±0,1',f'{y:+d}±0,1'))
    for x in cols:s.line((x,yy),(x,yy+90),.35)
    for j in range(10):s.line((50,yy+j*10),(240,yy+j*10),.35)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+7+10*i,q,3.5)
    # All TT lines fit above form 1, not in the lower-left empty region.
    notes=['1. Начало X, Y — ось нижнего отверстия;','    направления осей показаны на плане.',
           '2. Левый контур — полуокружность по крайним Y;',
           '    прямые к П1 и П8 параллельны X и касательны.',
           '    Верхняя дуга — полуокружность по X точек П3, П4.',
           '    Центры полуокружностей на осях отверстий.',
           '3. * Размеры для справок; габарит Y 36*.',
           '    Фаски: ±0,1 мм; ±1°.',
           '4. Остальные поверхности — по общему Ra.',
           '5. Учебный лист. Не для производства.']
    for i,line in enumerate(notes):s.text(652,447+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0220.step',ROOT/'SPURV-0220.pdf')
