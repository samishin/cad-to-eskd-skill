from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import draw_center
import math
def F(p):return (90+2*p[0],146-2*p[1])
def P(p):return (90+2*p[0],280-2*p[1])
def A(p):return (90+2*p[0],386-2*p[1])
def B(p):return (380+2*p[0],176-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut=None):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for loop in loops:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-3*u[0],q[1]-3*u[1]),(q[0]+3*u[0],q[1]+3*u[1]),.6)
    s.line((q[0]-6*n[0],q[1]-6*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-13*n[0],q[1]-13*n[1]+2.5,t,5)
def rough(s,tip,val,el=None):
    if el is None:el=tip
    else:
        s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def rottext(s,x,y,t,angle):
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(angle);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0221 Колодка наклонная')
    s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,p,P);cut(s,a,A,'no_hatch' if mut=='no_hatch_A' else None);cut(s,b,B,'no_hatch' if mut=='no_hatch_B' else None)
    s.text(182,301,'А-А',7);s.text(426,116,'Б-Б',7)
    s.hd(90,274,27,112,70,'92')
    s.vd(55,110,146,92,90,'18')
    s.vd(298,70,146,274,274,'38±0,1' if mut!='wrong_height_tol' else '38±0,2')
    # Slope start relative to left end: shared outer witness with overall length.
    s.line((140,110),(140,43),.22);s.line((90,45),(140,45),.22);s.arrow(90,45,-1,0);s.arrow(140,45,1,0);s.dtext(115,43.4,'25±0,1')
    # True shown chamfer: outer witness shared by overall length line.
    s.line((92,110),(92,83),.22);s.line((78,85),(97,85),.22);s.arrow(90,85,1,0);s.arrow(92,85,-1,0);s.text(82,83.4,'1×45°' if mut!='wrong_chamfer' else '2×45°')
    # Angle of the inclined face; located in the open region left/below
    # the upper vertex, between extended horizontal and actual sloping contour.
    cx,cy=180,70
    def q(r,a):
        t=math.radians(a);return cx+r*math.cos(t),cy-r*math.sin(t)
    s.line((180,70),(141,70),.22);s.arc(cx,cy,35,180,45,.22)
    s.arrow(*q(35,180),0,-1);s.arrow(*q(35,225),math.sqrt(.5),math.sqrt(.5))
    rottext(s,*q(31,202.5),"45°±30'" if mut!='wrong_angle' else '45°±1°',-67.5)
    rough(s,F((63,38)),'Ra 1,6' if mut!='wrong_top_ra' else 'Ra 6,3')
    # Top view: complete bore, slot and end cutout; explicit two-axis locators.
    s.vd(55,188,280,90,90,'46')
    # Pocket plan coordinates measured from left; three shared extension witnesses.
    for x,y in ((90,188),(198,202),(222,202),(246,202)):s.line((x,y),(x,169),.22)
    for x0,x1,t in ((90,198,'54'),(198,222,'12'),(222,246,'12')):
        s.line((x0,171),(x1,171),.22);s.arrow(x0,171,-1,0);s.arrow(x1,171,1,0);s.dtext((x0+x1)/2,169.4,t)
    # Bore centre extension lines use an axis only as witness, never as dimension.
    draw_center(s,(107,216),(137,216),anchors=[(122,216)])
    draw_center(s,(122,199),(122,280),anchors=[(122,216)])
    s.line((122,280),(122,293),.22);s.line((90,280),(90,293),.22);s.line((90,291),(122,291),.22);s.arrow(90,291,-1,0);s.arrow(122,291,1,0);s.dtext(106,289.4,'16')
    s.line((107,216),(68,216),.22);s.line((90,280),(68,280),.22);s.line((70,216),(70,280),.22);s.arrow(70,216,0,-1);s.arrow(70,280,0,1);s.dtext(68.2,248,'32',True)
    # R9 end cutout; independent oblique line to the left half of the true circular arc.
    theta=math.radians(150 if mut!='radius_on_axis' else 180);dx,dy=math.cos(theta),-math.sin(theta)
    c=(274,254);r=18 if mut!='wrong_radius_arc' else 20
    tip=(c[0]+r*dx,c[1]+r*dy);end=(c[0]-30*dx,c[1]-30*dy)
    draw_center(s,(249,254),(299,254),anchors=[c]);draw_center(s,(274,237),(274,271),anchors=[c])
    s.line(tip,end,.22);s.arrow(*tip,dx,dy)
    rottext(s,c[0]-17*dx-1.6*dy,c[1]-17*dy+1.6*dx,'R9±0,1' if mut!='wrong_radius' else 'R8±0,1',-30 if mut!='radius_on_axis' else 0)
    # End center Y13 and pocket Y27/width12; one common lower witness.
    s.line((299,254),(312,254),.22);s.line((274,280),(333,280),.22)
    s.line((310,254),(310,280),.22);s.arrow(310,254,0,-1);s.arrow(310,280,0,1);s.dtext(308.2,267,'13',True)
    for y,x0 in ((226,246),(202,246)):s.line((x0,y),(333,y),.22)
    for y0,y1,t in ((226,280,'27'),(202,226,'12±0,1' if mut!='wrong_width_tol' else '12±0,2')):
        s.line((331,y0),(331,y1),.22);s.arrow(331,y0,0,-1);s.arrow(331,y1,0,1);s.dtext(329.2,(y0+y1)/2,t,True)
    # A-A through Y33; B-B through X16. Marks outside the plan projection.
    if mut!='missing_cut_mark':
        for x in (62,281):
            s.line((x-3,214),(x+3,214),.6)
            d=-1 if mut!='wrong_cut_direction' else 1
            s.line((x,214-6*d),(x,214),.22);s.arrow(x,214,0,d)
            s.text(x+(5 if x>100 else -3),223,'А',5)
    for y in (180,304):mark(s,(122,y),(0,1),(-1,0),'Б')
    # A-A: pocket real floors Z30 and Z34. 4 mm has paper span 8, arrows outside.
    s.line((246,310),(305,310),.22);s.line((222,326),(305,326),.22);s.line((246,318),(288,318),.22)
    s.line((303,310),(303,326),.22);s.arrow(303,310,0,-1);s.arrow(303,326,0,1);s.dtext(301.2,318,'8±0,05' if mut!='wrong_depth_tol' else '8±0,1',True)
    s.line((286,304),(286,340),.22);s.arrow(286,310,0,1);s.arrow(286,318,0,-1);s.dtext(284.2,333,'4±0,05',True)
    rough(s,A((36,29)),'Ra 6,3' if mut!='wrong_slope_ra' else 'Ra 1,6',(146,308))
    # B-B: actual bore diameter at X16; cylindrical face address and bottom face Ra.
    draw_center(s,(444,133),(444,143),anchors=());draw_center(s,(444,164),(444,183),anchors=())
    if mut=='axis_through_bore':s.line((444,143),(444,164),.22)
    s.line((432,160),(456,160),.22);s.arrow(432,160,-1,0);s.arrow(456,160,1,0)
    s.dtext(444,158.4,'⌀12H8' if mut=='wrong_fit' else '⌀12H7',dev=('(+0,027)' if mut=='wrong_fit' else '(+0,018)',''))
    rough(s,B((26,15)),'Ra 0,8' if mut!='wrong_bore_ra' else 'Ra 3,2',(434,129))
    rough(s,B((7,0)),'Ra 3,2',(395,197))
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Внутренние углы кармана номинально острые.', '    Радиусы инструмента и технология не заданы.', '3. Материал и условия сопряжения не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[1]='    линейных размеров ±0,4 мм, углов ±1°.'
    for j,t in enumerate(notes):s.text(363 if mut=='old_tt' else 407,311+7*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0221.step',ROOT/'SPURV-0221.pdf')
