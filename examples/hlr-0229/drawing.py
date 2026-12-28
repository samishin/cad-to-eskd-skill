"""One A1, genuine CAD projections, actual cuts and true-size inclined face."""
import math
import cadquery as cq
from geometry import ROOT,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
def F(p):return (55+2*p[0],110-2*p[1])
def T(p):return (55+2*p[0],393-2*p[1])
def C(p):return (520+2*p[0],110-2*p[1])
def A(p):return (340+2*p[0],245-2*p[1])
def B(p):return (580+2*p[0],245-2*p[1])
def D(p):return (340+2*p[0],485-2*p[1])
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
def cross(s,c,r):
    x,y=c;s.center((x-r-3,y),(x+r+3,y),anchors=[c]);s.center((x,y-r-3),(x,y+r+3),anchors=[c])
def render(step,pdf,mut=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0229 - Кронштейн датчика')
    body=cq.importers.importStep(str(step)).val();f,t,c,a,b,d=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);outline(s,c,C);section(s,a,A,mut=='no_A_hatch');section(s,b,B,mut=='no_B_hatch');outline(s,d,D)
    s.text(440,176,'А–А' if mut!='wrong_A_label' else 'Б–Б',7);s.text(675,176,'Б–Б',7);s.text(440,324,'В (2:1)' if mut!='wrong_view_label' else 'Г (2:1)',7)
    for x in (43,271):mark(s,x,T((0,36))[1],'А',-1)
    for y in (197,407):mark_side(s,T((32,0))[0],y,'Б',-1)
    # Base size and left/right flange start/end, independent addresses from indicated faces.
    s.hd(55,247,417,393,393,'96±0,2' if mut!='wrong_L' else '95±0,2');s.vd(35,253,393,55,55,'70±0,2')
    s.hd(55,79,240,253,253,'12±0,2');s.hd(79,235,190,211,211,'78±0,2')
    s.vd(280,265,377,259,259,'56±0,2');s.vd(297,377,393,259,247,'8±0,2')
    s.hd(235,247,232,253,265,'6*',short=True);s.vd(314,253,265,235,247,'6*')
    # relief actual radius leader from quarter arc in top view
    x=92-math.sqrt(2);y=66-math.sqrt(2);s.leader(T((x,y)),(212,288),(181,288),'R2±0,2' if mut!='wrong_relief' else 'R3±0,2')
    cross(s,T((22,24)),8);s.leader(T((22+4/math.sqrt(2),24-4/math.sqrt(2))),(121,367),(166,367),'⌀8±0,1')
    s.hd(55,99,405,393,348,'22±0,1');s.vd(46 if mut=='old_base_spacing' else 44,345,393,90,55,'24±0,1')
    # True bend leg lengths, thickness, radius callouts on actual cuts.
    s.vd(558,185,233,544,544,'24±0,2' if mut!='wrong_up_run' else '25±0,2')
    s.leader(A((96+4/math.sqrt(2),6-4/math.sqrt(2))),(555,256),(576,256),'R4±0,2' if mut!='wrong_up_R' else 'R5±0,2')
    s.line((340,241),(325,241),.22);s.line((340,245),(325,245),.22);s.line((327,234),(327,252),.22);s.arrow(327,241,0,1);s.arrow(327,245,0,-1);s.dtext(325 if mut=='old_thickness_text_overlap' else 322.5,243,'2±0,1',True)
    # 90° uses arc with tangency directions, outside solid; extension references geometric tangent.
    s.line(A((96,2)),A((89,2)),.22)
    s.line(A((100,6)),A((100,1)),.22)
    # Opening angles are specified against named adjoining surfaces; separate small angular detail drawing.
    s.arc(540,241,24,90,90,.22);s.arrow(540,217,-1,0);s.arrow(516,241,0,1);s.dtext(512,211,'90°±1°' if mut!='wrong_up_angle' else '95°±1°')
    th=math.radians(30)
    s.leader(B((70+5*math.sin(th),-5+5*math.cos(th))),(735,229.019237886),(762,229.019237886),'R5±0,2')
    # Parallel offset dimension on sloped leg, with perpendicular extensions.
    rad=math.radians(60);p=B((70+5*math.sin(rad),-5+5*math.cos(rad)));q=B((70+5*math.sin(rad)+30*math.cos(rad),-5+5*math.cos(rad)-30*math.sin(rad)))
    v=(-math.sin(rad),math.cos(rad));off=22
    p2=(p[0]+off*v[0],p[1]+off*v[1]);q2=(q[0]+off*v[0],q[1]+off*v[1]);s.line(p,(p2[0]+2*v[0],p2[1]+2*v[1]),.22);s.line(q,(q2[0]+2*v[0],q2[1]+2*v[1]),.22)
    s.line(p2,q2,.22);s.arrow(*p2,-.5,-math.sqrt(3)/2);s.arrow(*q2,.5,math.sqrt(3)/2)
    s.c.saveState();s.c.translate(*s.p((p2[0]+q2[0])/2+2,(p2[1]+q2[1])/2-1));s.c.rotate(-60);from reportlab.pdfbase import pdfmetrics;from sheet_style import CAP;s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'30±0,2' if mut!='wrong_down_run' else '31±0,2');s.c.restoreState()
    xx=580+2*(70+5/math.sqrt(3));s.arc(xx,245,20,180,120,.22);s.arrow(xx-20,245,0,-1);s.arrow(xx+10,245+10*math.sqrt(3),math.sqrt(3)/2,-.5);s.dtext(xx-31,271,'120°±1°' if mut!='wrong_down_angle' else '60°±1°')
    # left view upright slot and independently address from first flange tangent.
    x,y=C((-36,18));s.center((x-19,y),(x+19,y),anchors=[(x,y)]);s.center((x,y-9),(x,y+9),anchors=[(x,y)])
    s.hd(x-16,x+16,46 if mut=='old_slot_spacing' else 38,y,y,'16±0,1');s.vd(x+26 if mut=='old_slot_width_cross' else x-28,y-6,y+6,x+10 if mut=='old_slot_width_cross' else x-10,x+10 if mut=='old_slot_width_cross' else x-10,'6±0,1')
    s.hd(x,504,153,y,110,'28±0,1');s.vd(535,74,98,x+16,520,'12±0,1')
    s.leader((x+10+3*math.sqrt(2),y+3*math.sqrt(2)),(x+26,y+16),(x+48,y+16),'2 R3*')
    # View direction is normal to inclined face; real circles in auxiliary projection.
    # B–B vector toward face: arrow from upper right along (-sin,-cos) model vector.
    bx,by=B((85,-15));tip=(bx+6,by-3.5);ux,uy=-math.sqrt(3)/2,.5
    # Figure 14: dedicated viewing direction, not a dimension arrow.
    n=2.7 if mut=='old_view_arrow' else 5.5
    half=.55 if mut=='old_view_arrow' else n*math.tan(math.radians(17.5/2))
    tail=(tip[0]-19.5*ux,tip[1]-19.5*uy);base=(tip[0]-n*ux,tip[1]-n*uy)
    s.line(tail,tip,.22)
    s.poly([tip,(base[0]-half*uy,base[1]+half*ux),(base[0]+half*uy,base[1]-half*ux)],fill=1)
    s.text(bx+27,by-14,'В',7)
    proj=35+5*math.sqrt(3)/2
    for i,(X,ss,r) in enumerate(((32,16,3),(68,22,4.5))):
        cc=D((X,proj+ss));cross(s,cc,2*r)
        s.leader((cc[0]+r*math.sqrt(2),cc[1]-r*math.sqrt(2)),(cc[0]+36,cc[1]-20),(cc[0]+66,cc[1]-20),'О'+str(i+1) if mut!='swap_O' else 'О'+str(2-i))
    # True-size coordinates measured from left edge of rear flange x=12 and tangent s=0.
    cols=(340,379,424,469,515);yy=502
    s.text(427,496,'Отверстия наклонной полки',3.5)
    for x in cols:s.line((x,yy),(x,yy+27),.35)
    for j in range(4):s.line((340,yy+9*j),(515,yy+9*j),.35)
    for i,row in enumerate((('Поз.','X, мм','s, мм','⌀, мм'),('О1','20±0,1','16±0,1','6±0,1'),('О2','56±0,1','22±0,1','9±0,1'))):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+6+9*i,q,3.5)
    notes=['1. Толщина постоянная на всех участках.',
           '2. Паз сквозной в вертикальной полке; 2 дуги R3.',
           '3. О1, О2 сквозные по нормали к наклонной полке.',
           '    X — от левого края полки; s — от линии касания.',
           '4. Длина каждой полки от касания сгиба до торца.',
           '5. Ra 3,2 — стенки отверстий и паза.',
           '6. Остальные поверхности по общему Ra.',
           '7. * Размеры для справок.',
           '8. Учебный лист. Не для производства.']
    if mut=='wrong_ra':notes[5]='5. Ra 1,6 — стенки отверстий и паза.'
    for i,q in enumerate(notes):s.text(652,459+8*i,q,3.5,False)
    if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation='СПУРВ.0229',name='Кронштейн датчика',material='',scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0229.step',ROOT/'SPURV-0229.pdf')
