from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594
        pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
        self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName="Drawing")
        self.c.setAuthor("СПУРВ");self.events=[]
def F(p):return (135+2*p[0],185-2*p[1])
def P(p):return (135+2*p[0],323-2*p[1])
def A(p):return (365+2*p[0],185-2*p[1])
def B(p):return (615+2*p[0],185-2*p[1])
def D(p):return (365+2*p[0],340-2*p[1])
def E(p):return (615+2*p[0],340-2*p[1])
def L(p):return (135+5*(p[0]-27),493-5*(p[1]-47))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut=None,removed=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for loop in loops:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1800,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    if removed:
        for line in g['section']:
            for a,b in zip(line,line[1:]):
                if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
    else:projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-3*u[0],q[1]-3*u[1]),(q[0]+3*u[0],q[1]+3*u[1]),.6)
    s.line((q[0]-6*n[0],q[1]-6*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-13*n[0],q[1]-13*n[1]+2.5,t,5)
def rough(s,tip,val,el):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def rottext(s,x,y,t,angle):
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(angle);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def pol(c,r,angle):
    t=math.radians(angle);return (c[0]+r*math.cos(t),c[1]-r*math.sin(t))
def angle(s,c,a,b,r,label,mut=None,offset=0):
    # Arc tangent arrows point to endpoints, distinct from radial/axial center lines.
    s.arc(*c,r,a,b-a,.22)
    for th,sgn in ((a,-1),(b,1)):
        t=math.radians(th);s.arrow(*pol(c,r,th),-sgn*math.sin(t),-sgn*math.cos(t))
    mid=(a+b)/2
    rottext(s,*pol(c,r+3+offset if mid>0 else r-2-offset,mid),label,mid-90 if mid>0 else mid+90)
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b,d,e=views(solid);s=Sheet(pdf);s.c.setTitle('СПУРВ.0233 Стакан измерительный')
    s.rect(20,5,836,589,.6)
    projection(s,f,F);projection(s,p,P)
    cut(s,a,A,'no_hatch' if mut=='no_hatch_A' else None);cut(s,b,B,'no_hatch' if mut=='no_hatch_B' else None)
    cut(s,d,D,'no_hatch' if mut=='no_hatch_D' else None,True);cut(s,e,E,'no_hatch' if mut=='no_hatch_E' else None,True)
    # First-angle front/top; the two radial full cuts are separately identified.
    for fn in (F,B):
        if fn==F:
            draw_center(s,(135,81),(135,105));draw_center(s,(135,117),(135,193))
        else:
            draw_center(s,(615,81),(615,96));draw_center(s,(615,108),(615,193))
    draw_center(s,A((0,-4)),A((0,52)))
    for fn in (P,D,E):
        cx,cy=fn((0,0));draw_center(s,(cx-69,cy),(cx+69,cy),anchors=[(cx,cy)]);draw_center(s,(cx,cy-69),(cx,cy+69),anchors=[(cx,cy)])
    s.text(365,57,'А-А',7);s.text(615,57,'Б-Б',7);s.text(365,253,'Г-Г',7);s.text(615,253,'Д-Д',7)
    for th,lab in ((-35,'А'),(85,'Б')):
        t=math.radians(th);u=(math.cos(t),-math.sin(t));n=(-math.sin(t),-math.cos(t))
        for sign in (-1,1):
            q=(135+sign*74*u[0],323+sign*74*u[1]);mark(s,q,u,n if mut!='wrong_cut_dir' or lab!='А' else (-n[0],-n[1]),lab)
    for z,lab in ((18,'Г'),(32,'Д')):
        if mut=='missing_cut_mark' and lab=='Г':continue
        for x in (65,205):mark(s,(x,F((0,z))[1]),(1,0),(0,1),lab)
    s.vd(43,89,185,81,71,'48')
    s.vd(229,169,185,187,195,'8')
    s.vd(219,89,101,189,191,'6')
    # Body and rim nominal diameters: extension lines from actual cylindrical generators.
    s.line((83,112),(187,112),.22);s.arrow(83,112,-1,0);s.arrow(187,112,1,0);s.dtext(135,110.4,'⌀52')
    # Above front view, actual rim cylinder diameter not the top chamfer diameter.
    s.hd(79,191,73,91,91,'⌀56')
    # Flange diameter in upper view measured along uncut Y.
    s.vd(48,259,387,135,135,'⌀64')
    s.line((135,392),(135,411),.22);s.line((195,323+2*math.sqrt(32**2-30**2)),(195,411),.22)
    s.line((135,409),(195,409),.22);s.arrow(135,409,-1,0);s.arrow(195,409,1,0);s.dtext(165,407.4,'30')
    # A-A: blind bottom, bore size, first window opening and Ra from real faces.
    s.vd(279,169,185,325,301,'8')
    # Bore diameter in clear aperture; centerline split locally to prevent ink collision.
    # Position dimension high enough to leave the rim detail unobstructed.
    s.line((575,104),(655,104),.22);s.arrow(575,104,-1,0);s.arrow(655,104,1,0)
    s.dtext(615,102.4,'⌀40H7' if mut!='wrong_fit' else '⌀40H8',dev=('(+0,025)',''))
    # First window bottom Z14, width 9; second window bottom Z28, width 8. Separate sections.
    for fn,x,lo,hi,label,tag in ((A,454,14,23,'9±0,1','A'),(B,704,28,36,'8±0,1','B')):
        y0,y1=fn((0,hi))[1],fn((0,lo))[1];bx=fn((26,0))[0]
        s.line((bx,y0),(x+2,y0),.22);s.line((bx,y1),(x+24,y1),.22)
        s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-1.8,(y0+y1)/2,label if mut!='wrong_height_'+tag else '7±0,1',True)
        yb=fn((0,0))[1];s.line((fn((32,0))[0],yb),(x+24,yb),.22)
        s.line((x+22,y1),(x+22,yb),.22);s.arrow(x+22,y1,0,-1);s.arrow(x+22,yb,0,1);s.dtext(x+20.2,(y1+yb)/2,str(lo),True)
    rough(s,A((-20,17)),'Ra 1,6',(338,160))
    rough(s,A((23,14)),'Ra 3,2' if mut!='swap_ra' else 'Ra 6,3',(378,151))
    rough(s,B((23,28)),'Ra 6,3' if mut!='swap_ra' else 'Ra 3,2',(632,122))
    # Removed transverse sections expose exact radial window ends. Separate start and span,
    # angular arcs outside wall, with radial extension lines from actual cut corners.
    for fn,aa,bb,ref,start,span,tag in ((D,-60,-10,0,'60°', "50°±30'",'D'),(E,65,105,0,'65°',"40°±30'",'E')):
        c=fn((0,0))
        for v in (aa,bb):s.line(pol(c,52,v),pol(c,95,v),.22)
        # reference +X direction from physically indexed flat on top view.
        s.line(pol(c,69,0),pol(c,95,0),.22)
        if tag=='D':
            angle(s,c,aa,bb,77,span if mut!='wrong_angle_D' else "55°±30'",offset=-5 if mut=='old_angle_overlap' else 0)
            angle(s,c,aa,0,91,start,offset=1)
        else:
            angle(s,c,aa,bb,77,span if mut!='wrong_angle_E' else "45°±30'")
            angle(s,c,0,aa,91,start,offset=1)
    # Enlarged local rim bevel from A-A (true section contour, clipped to circular window).
    source=A((27,47));s.circle(*source,12,.22)
    tip=pol(source,12,45);bend=(source[0]+23,source[1]-19);end=(source[0]+37,source[1]-19)
    s.line(tip,bend,.22)
    if mut!='missing_detail_shelf':s.line(bend,end,.22)
    s.text((bend[0]+end[0])/2,bend[1]-1.6,'Е',7)
    s.text(135,445,'Е (5:1)',7)
    s.c.saveState();clip=s.c.beginPath();clip.circle(*s.p(135,493),30*U);s.c.clipPath(clip,stroke=0,fill=0)
    cut(s,a,L,removed=True);s.c.restoreState()
    s.circle(135,493,30,.22)
    # Actual 1mm leg scales to 5mm; outside arrows and two actual end witnesses.
    # bevel endpoints x27,z48 and x28,z47 => (135,488),(140,493).
    s.line((135,488),(135,458),.22);s.line((140,493),(140,458),.22)
    s.line((125,460),(175,460),.22);s.arrow(135,460,1,0);s.arrow(140,460,-1,0)
    s.text(159,458.4,'1×45°' if mut!='wrong_chamfer' else '2×45°')
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. +X направлена к лыске фланца; оси','    сечений Г-Г и Д-Д согласованы с видом сверху.', '3. Материал, сопряжения, технология не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[2]='2. +X направлена от лыски фланца; оси'
    for j,t in enumerate(notes):s.text(620 if mut=='old_tt' else 654,474+8*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',page_format='А1')
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0233.step',ROOT/'SPURV-0233.pdf')
