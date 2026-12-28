"""One A1 paper-oriented sheet: actual opposing cone dimensions and slot communication."""
import math
import cadquery as cq
from geometry import ROOT,views,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
from centerlines import draw_center
def F(p):return (50+2*p[0],283-2*p[1])
def T(p):return (50+2*p[0],489-2*p[1])
def D(p):return (50+2*p[0],44-2*p[1])
def A(p):return (350+2*p[0],150-2*p[1])
def B(p):return (350+2*p[0],280-2*p[1])
def C(p):return (350+2*p[0],410-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,mut=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not mut:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    outline(s,g['full'],fn)
def mark(s,tip,d,t):
    x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-9*dx,y-9*dy),(x,y),s.thin);s.arrow(x,y,dx,dy)
    if abs(dx)<.1:s.text(x,y-17*dy,t,7)
    else:s.text(x-16*dx,y-16*dy-1,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def datum_bottom(s,x,y,t):
    s.poly([(x-2,y),(x+2,y),(x,y+3)],fill=1);s.line((x,y+3),(x,y+9),s.thin);s.rect(x-4,y+9,x+4,y+17,s.thin);s.text(x,y+15,t,3.5)
def datum_left(s,x,y,t):
    s.poly([(x,y-2),(x,y+2),(x-3,y)],fill=1);s.line((x-3,y),(x-9,y),s.thin);s.rect(x-17,y-4,x-9,y+4,s.thin);s.text(x-13,y+2,t,3.5)
def cross(s,c,r):
    x,y=c;s.center((x-r-3,y),(x+r+3,y),anchors=[c]);s.center((x,y-r-3),(x,y+r+3),anchors=[c])
def angle(s,c,r,start,sweep,txt,baseline):
    x,y=c;s.arc(x,y,r,start,sweep,s.thin)
    for a0,sign in ((start,-1),(start+sweep,1)):
        a=math.radians(a0);tip=(x+r*math.cos(a),y-r*math.sin(a))
        s.arrow(*tip,-sign*math.sin(a),-sign*math.cos(a))
    s.dtext(x,baseline,txt)
def render(step,pdf,mut=None,*,body=None,view_data=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0244 - Плита контрольная')
    if mut=='old_width':s.thin=.22;s.axis_width=.2
    body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,d,a,b,c=views(body) if view_data is None else view_data
    s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,A,mut=='no_A_hatch');section(s,b,B,mut=='no_B_hatch');section(s,c,C,mut=='no_C_hatch')
    for label,x,y in (('А–А',476,66),('Б–Б',430,210),('В–В',430,330)):s.text(x,y,label if mut!='wrong_C_label' or label!='В–В' else 'Б–Б',7)
    s.hd(50,302,306,283,283,'126±0,2' if mut!='wrong_length' else '127±0,2')
    s.vd(35,235,283,50,50,'24±0,2');s.vd(35,44,204,50,50,'80±0,2')
    # First-angle views: lower face above front and upper face below front.
    for q in ((39,433),(313,433)):mark(s,q,(0,-1),'А')
    for q in ((134,317),(134,500)):mark(s,q,(-1,0),'Б')
    for q in ((238,317),(238,500)):mark(s,q,(1,0) if mut=='reverse_C' else (-1,0),'В')
    # Actual hole centers on both views. The partial rim is not reconstructed.
    cross(s,T((42,28)),24);cross(s,T((94,57)),12)
    cross(s,D((42,-28)),10);cross(s,D((94,-57)),30)
    # End center of the true semicircle. Its radius is derived from width, not independently dimensioned.
    s.center((50,405),(195,405),anchors=[(180,405)])
    s.center((180,391),(180,419),anchors=[(180,405)])
    s.leader(T((42-12/math.sqrt(2),28-12/math.sqrt(2))),(91,464),(69,464),'О1' if mut!='swap_O1' else 'О2')
    s.leader(D((94+15/math.sqrt(2),-57-15/math.sqrt(2))),(284,185),(308,185),'О2')
    # Three slot independent dimensions from true top and true transverse cut B–B.
    s.hd(50,190,514,489,405,'70±0,1' if mut!='wrong_slot_length' else '71±0,1')
    s.vd(35,405,489,50,50,'42±0,1' if mut!='wrong_slot_y' else '43±0,1')
    s.vd(208,395,415,180,180,'10±0,1' if mut!='wrong_slot_width' else '11±0,1')
    # Slot depth is measured from the real upper plane to the actual floor (B cut).
    s.vd(436,232,252,444,444,'10±0,1' if mut!='wrong_slot_depth' else '11±0,1')
    # True full cone D,d,α are independent; do not constrain derived axial cone length.
    s.hd(410,458,82,102,102,'⌀24±0,1' if mut!='wrong_O1_major' else '⌀25±0,1')
    s.hd(424,444,170,150,150,'⌀10±0,1' if mut!='wrong_O1_minor' else '⌀11±0,1')
    # Apex z12, formed by extending both cone generators. Arc lies on true included angle.
    angle(s,(434,126),28,45,90,'90°±0,5°' if mut!='wrong_O1_angle' else '45°±0,5°',95)
    draw_center(s,(434,101),(434,159),width=s.thin)
    # C-C bottom cone: D at true lower entrance and d at the upper face; no duplicate cone depth.
    s.hd(434,494,445,410,410,'⌀30±0,1' if mut!='wrong_O2_major' else '⌀31±0,1')
    s.hd(452,476,347,362,362,'⌀12±0,1' if mut!='wrong_O2_minor' else '⌀13±0,1')
    yc=410-2*(15/math.sqrt(3));angle(s,(464,yc),28,210,120,'120°±0,5°' if mut!='wrong_O2_angle' else '60°±0,5°',431)
    draw_center(s,(464,355),(464,416),width=s.thin)
    # B actual interrupted face and true section centre, no virtual contour.
    draw_center(s,(406,225),(406,287),width=s.thin)
    # Physical datums on full surfaces, not on unrelated dimensions.
    datum_bottom(s,375,150,'Г' if mut!='wrong_datum' else 'Д')
    s.line((50,235),(50,219),s.thin);datum_left(s,50,222,'Д')
    datum_bottom(s,280,489,'Е')
    # Local surface symbols and exact scope in TT.
    rough(s,(416,108),(393,169),'1,6' if mut!='wrong_ra' else '3,2')
    rough(s,(442,252),(467,214),'3,2')
    cols=(642,679,729,779,833);yy=338
    s.text(737,332,'Координаты отверстий',4.2)
    rows=[('Поз.','X, мм','Y, мм','Вход'),('О1','42±0,1','28±0,1','Верх'),('О2','94±0,1','57±0,1' if mut!='wrong_O2_y' else '58±0,1','Низ')]
    for x in cols:s.line((x,yy),(x,yy+27),s.thin)
    for i in range(4):s.line((cols[0],yy+i*9),(cols[-1],yy+i*9),s.thin)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+6.5+9*i,q,3.5)
    notes=['1. Координаты X от базы Д, Y от базы Е.',
           '2. О1, О2 сквозные, входы конические.',
           '    Углы указаны как полные углы конусов.',
           '3. Верхний паз сообщается только с конусом О1.',
           '    Торец паза полуокружный, R=5*.',
           '4. Ra 1,6 — обе конические поверхности.',
           '    Ra 3,2 — цилиндрические стенки отверстий,',
           '    плоскость дна и стенки паза.',
           '5. * Размер для справок.',
           '6. Остальные поверхности по общему Ra.',
           '7. Учебный лист. Не для производства.']
    if mut=='wrong_scope':notes[3]='3. Верхний паз сообщается с конусом О2.'
    for i,q in enumerate(notes):s.text(652,443+8*i,q,3.5,False)
    if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
    form1(s,designation='СПУРВ.0244',name='Плита контрольная',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0244.step',ROOT/'SPURV-0244.pdf')
