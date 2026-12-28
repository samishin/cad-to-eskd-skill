"""One A1: three orthogonal views, actual A-A and B-B."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
def F(p):return (75+2*p[0],185-2*p[1])
def T(p):return (75+2*p[0],425-2*p[1])
def L(p):return (500+2*p[0],185-2*p[1])
def A(p):return (550+2*p[0],185-2*p[1])
def B(p):return (760+2*p[0],370-2*p[1])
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
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*7),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def crosshair(s,c,r):
    x,y=c;s.center((x-r-4,y),(x+r+4,y),anchors=[c]);s.center((x,y-r-4),(x,y+r+4),anchors=[c])
def shortvd(s,x,a,b,xa,xb,t):
    for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a-5),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,(a+b)/2,t,True)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,l,a,b=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);outline(s,l,L)
    section(s,a,A,mutation=='no_hatch_A');section(s,b,B,mutation=='no_hatch_B')
    s.text(670,88,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7);s.text(688,253,'Б–Б',7)
    for x in (61,327):mark(s,x,317,'А',1 if mutation=='reverse_section' else -1)
    for y in (268,438):mark_side(s,239,y,'Б',1)
    # First-angle front, left view on right, top view under the front.
    s.vd(43,121,185,75,75,'32±0,2')
    s.line((75,185),(75,237),.22);s.line((315,185),(315,237),.22)
    s.line((75,235),(315,235),.22);s.arrow(75,235,-1,0);s.arrow(315,235,1,0);s.dtext(195,233.4,'120±0,2' if mutation!='wrong_length' else '121±0,2')
    s.center((239,165),(239,185))
    s.line((239,185),(239,212),.22);s.line((75,210),(239,210),.22);s.arrow(75,210,-1,0);s.arrow(239,210,1,0);s.dtext(157,208.4,'82±0,1' if mutation!='wrong_u_center' else '83±0,1')
    r=14/math.sqrt(2);tip=(239+r,185-r);s.leader(tip,(270,154),(305,154),'R7±0,1' if mutation!='wrong_u_radius' else 'R8±0,1')
    s.line((356,185),(356,237),.22);s.line((500,185),(500,237),.22)
    s.line((356,235),(500,235),.22);s.arrow(356,235,-1,0);s.arrow(500,235,1,0);s.dtext(428,233.4,'72±0,2')
    s.line((436,137),(436,209),.22);s.line((436,207),(500,207),.22);s.arrow(436,207,-1,0);s.arrow(500,207,1,0);s.dtext(468,205.4,'32±0,1')
    s.vd(333,137,185,356,356,'24±0,2')
    s.center((468,141),(468,148))
    s.hd(468,500,101,141,121,'16±0,1')
    crosshair(s,(392,161),12)
    s.vd(345,161,185,392,356,'12±0,1')
    q=12/math.sqrt(2);s.leader((392-q,161-q),(374,112),(347,112),'⌀12±0,1' if mutation!='wrong_bore' else '⌀13±0,1')
    rough(s,(478,131),(505,71),'1,6' if mutation!='wrong_v_ra' else '3,2')
    rough(s,(458,131),(424,86),'1,6')
    # Keyway plan: exact semicircular stop radius derived from width.
    s.center((241,317),(321,317),anchors=[(255,317)])
    s.center((255,303),(255,331),anchors=[(255,317)])
    s.hd(255,315,263,317,281,'30±0,1' if mutation!='wrong_key_stop' else '31±0,1')
    s.vd(345,307,327,315,315,'10±0,1' if mutation!='wrong_key_width' else '11±0,1')
    s.vd(365,281,317,315,321,'18±0,1')
    k=10/math.sqrt(2);s.leader((255-k,317-k),(208,270),(177,270),'R5*')
    # A-A: blind hole cylinder length and stopped key floor; cone actual.
    s.center((541,161),(621,161),anchors=[(550,161),(606,161)])
    s.hd(550,606,112,149,149,'28±0,1' if mutation!='wrong_bore_depth' else '29±0,1')
    rough(s,(580,149),(575,126),'3,2' if mutation!='wrong_bore_ra' else '1,6')
    rough(s,(754,147),(760,118),'3,2' if mutation!='wrong_key_ra' else '1,6')
    rough(s,(714,171),(726,203),'3,2')
    shortvd(s,813,137,147,790,790,'5±0,1' if mutation!='wrong_key_depth' else '6±0,1')
    # B-B: real V angle 90°, actual slope witness extension and tangent arrows.
    s.vd(784,306,326,760,728,'10±0,1' if mutation!='wrong_v_depth' else '11±0,1')
    apex=(728,326);rad=36;d=rad/math.sqrt(2)
    s.line((708,306),(701,299),.22);s.line((748,306),(755,299),.22)
    s.arc(*apex,rad,45,90,.22);s.arrow(728-d,326-d,-1/math.sqrt(2),1/math.sqrt(2));s.arrow(728+d,326-d,1/math.sqrt(2),1/math.sqrt(2))
    s.dtext(728,286.5,'90°±1°' if mutation!='wrong_v_angle' else '92°±1°')
    # TT is bounded to the width of Form 1.
    notes=['1. V-паз сквозной вдоль длины; U-паз — поперёк.',
           '    Центр U-паза в нижней плоскости.',
           '2. Ось отверстия и открытого паза совпадает в плане.',
           '3. Угол конуса отверстия 118°±1°.' if mutation!='wrong_tip_angle' else '3. Угол конуса отверстия 120°±1°.',
           '4. * Размер для справок. Торец паза — полуокружность.',
           '5. Остальные поверхности — по общему Ra.',
           '6. Учебный лист. Не для производства.']
    for i,line in enumerate(notes):s.text(652,473+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0218.step',ROOT/'SPURV-0218.pdf')
