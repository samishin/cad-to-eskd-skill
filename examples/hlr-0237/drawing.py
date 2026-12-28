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
def F(p):return (215+2*p[0],160-2*p[1])
def P(p):return (215+2*p[0],325-2*p[1])
def A(p):return (550+2*p[0],165-2*p[1])
def B(p):return (550+2*p[0],285-2*p[1])
def C(p):return (470+5*(p[0]-29),425-5*(p[1]-6.5))
def D(p):return (670+5*(p[0]-24),425-5*(p[1]-4.75))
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
def mark(s,q,n,t):
    s.line((q[0],q[1]-3),(q[0],q[1]+3),.6)
    s.line((q[0]-6*n,q[1]),q,.22);s.arrow(*q,n,0)
    s.text(q[0]-13*n,q[1]+2.5,t,5)
def rough(s,tip,val,el):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def rottext(s,x,y,t,angle):
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(angle);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def pol(c,r,angle):
    t=math.radians(angle);return (c[0]+r*math.cos(t),c[1]-r*math.sin(t))
def angle(s,c,a,b,r,label,mut=None):
    s.arc(*c,r,a,b-a,.22)
    for th,sgn in ((a,-1),(b,1)):
        t=math.radians(th);s.arrow(*pol(c,r,th),-sgn*math.sin(t),-sgn*math.cos(t))
    mid=(a+b)/2
    rottext(s,*pol(c,r+3 if mut=='old_angle_overlap' else r-2,mid),label,mid+90)
def radial(s,c,r,th,label,el=None,convex=False):
    t=math.radians(th);d=(math.cos(t),-math.sin(t));tip=pol(c,r,th)
    if convex:
        el=(tip[0]+20*d[0],tip[1]+20*d[1]);n=(-d[0],-d[1])
    else:
        el=(c[0]-14*d[0],c[1]-14*d[1]);n=d
    end=(el[0]+(-27 if convex else 30),el[1])
    s.line(tip,el,.22);s.arrow(*tip,*n);s.line(el,end,.22);s.text((el[0]+end[0])/2,el[1]-1.6,label,3.5)
def source_detail(s,source,r,label,bend,end,mut=None):
    s.circle(*source,r,.22)
    a=math.atan2(-(bend[1]-source[1]),bend[0]-source[0]);tip=pol(source,r,math.degrees(a))
    s.line(tip,bend,.22)
    if mut!='missing_detail_shelf':s.line(bend,end,.22)
    s.text((bend[0]+end[0])/2,bend[1]-1.6,label,7)
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid);s=Sheet(pdf);s.c.setTitle('СПУРВ.0237 Панель формованная')
    s.rect(20,5,836,589,.6)
    projection(s,f,F);projection(s,p,P)
    cut(s,a,A,'no_hatch' if mut=='no_hatch_A' else None);cut(s,b,B,'no_hatch' if mut=='no_hatch_B' else None)
    # ГОСТ 2.305-2008 §9.5, ГОСТ 2.303 thin imaginary transitions:
    # in the plan show hypothetical intersections of the cone and upper flats, not sharp BRep edges.
    # Exact tangent continuation: r=12.5 − (12.5 − (7.5+5cos30))/tan30.
    top_r0=12.5-(12.5-(7.5+5*math.cos(math.pi/6)))/math.tan(math.pi/6)
    top_r1=29+((7.5-6*math.cos(math.pi/6))-1.5)/math.tan(math.pi/6)
    c=P((-38,8))
    if mut!='missing_conditional':
        s.circle(*c,2*top_r0,.6 if mut=='thick_conditional' else .22);s.circle(*c,2*top_r1,.22)
    for xx,yy,ext in ((-38,8,66),(40,-12,32)):
        cx,cy=P((xx,yy));draw_center(s,(cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)])
        draw_center(s,(cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
    for fn,u,z0,z1 in ((A,8,-4,16),(B,12,-4,13)):
        draw_center(s,fn((u,z0)),fn((u,z1)))
    s.text(550,96,'А-А',7);s.text(550,225,'Б-Б',7)
    for x,n,lab in ((139,-1,'А'),(295,1,'Б')):
        if mut=='missing_cut_mark' and lab=='А':continue
        for y in (215,435):mark(s,(x,y),-n if mut=='wrong_cut_dir' and lab=='А' else n,lab)
    # Panel nominal envelope and independently located two feature axes.
    s.hd(59,371,87,157,157,'156')
    s.vd(40,225,425,59,59,'100')
    # X locating dimensions on the front (not over the top-view cutting trace).
    for x,y0,y1 in ((139,131,166),(295,138,166)):draw_center(s,(x,y0),(x,y1))
    s.line((139,131),(139,111),.22);s.line((295,138),(295,98),.22)
    for x,y,t in ((139,113,'40'),(295,100,'118')):
        s.line((59,y),(x,y),.22);s.arrow(59,y,-1,0);s.arrow(x,y,1,0);s.dtext((59+x)/2,y-1.6,t)
    # Y positions from lower panel edge, extension from independent axes.
    for x,y,cx,t in ((53,309,73,'58'),(391,349,327,'38')):
        s.line((cx,y),(x+(-2 if x<cx else 2),y),.22);s.line((59 if x<cx else 371,425),(x+(-2 if x<cx else 2),425),.22)
        s.line((x,y),(x,425),.22);s.arrow(x,y,0,-1);s.arrow(x,425,0,1);s.dtext(x-1.8,(y+425)/2,t,True)
    # A-A: actual plateau diameter and height from top base, not from nominal midsurface.
    s.hd(546,586,117,140,140,'⌀20')
    s.vd(675,140,162,586,650,'11' if mut!='wrong_form_height' else '10')
    # Normal thickness across a genuine planar region, short external arrows.
    s.line((450,162),(424,162),.22);s.line((450,165),(424,165),.22)
    s.line((426,152),(426,188),.22);s.arrow(426,162,0,1);s.arrow(426,165,0,-1);s.dtext(424.2,178,'1,5±0,1' if mut!='wrong_t' else '1,8±0,1',True)
    rough(s,A((3,12.5)),'Ra 3,2',(553,130))
    # B-B: actual inner cylinder diameter and total flange end height.
    s.hd(554,594,246,267,267,'⌀20' if mut!='wrong_collar_dia' else '⌀21')
    s.vd(675,267,285,597,650,'9')
    rough(s,B((2,7)),'Ra 6,3' if mut!='wrong_ra' else 'Ra 3,2',(565,258))
    # True details with distinct source circles and linked title.
    src=A((29,6.5));source_detail(s,src,28,'В',(633,121),(648,121),mut)
    src2=B((24,4.75));source_detail(s,src2,13,'Г',(621,253),(638,253))
    s.text(470,342,'В (5:1)',7);s.text(670,375,'Г (5:1)',7)
    for g,fn,c,rad in ((a,C,(470,425),70),(b,D,(670,425),32.5)):
        s.c.saveState();clip=s.c.beginPath();clip.circle(*s.p(*c),rad*U);s.c.clipPath(clip,stroke=0,fill=0)
        detail_fn=(lambda p:(470+4*(p[0]-29),425-4*(p[1]-6.5))) if fn==C and mut=='wrong_detail_scale' else fn
        cut(s,g,detail_fn,'no_hatch' if mut==('no_hatch_C' if fn==C else 'no_hatch_D') else None,removed=True);s.c.restoreState();s.circle(*c,rad,.22)
    # Верхние действительные сопряжения R5/R6: точка лежит на аналитической дуге,
    # размерная линия физически совпадает со своим радиусом, не с осевой.
    radial(s,C((18,7.5)),25,75,'R5' if mut!='wrong_R1' else 'R4',convex=True)
    radial(s,C((40,7.5)),30,-105,'R6' if mut!='wrong_R2' else 'R7')
    # True theoretical intersection of the upper cone and plateau, with two distinct angle rays.
    o=C((8+top_r0,12.5))
    s.line(o,pol(o,47,0),.22);s.line(o,C((20.5,7.5+5*math.cos(math.pi/6))),.22)
    angle(s,o,-30,0,40,"30°±30'" if mut!='wrong_angle' else "35°±30'",mut)
    radial(s,D((26.75,4.75)),16.25,225,'R3,25' if mut!='wrong_collar_R' else 'R3,5')
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Толщина на всех участках задана по нормали.', '3. Тонкие окружности — условные линии','    плавных переходов на виде сверху.', '4. Материал, технология и развёртка не заданы.', '5. Остальные поверхности не нормированы.', '6. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[2]='2. Толщина на всех участках задана по вертикали.'
    for j,t in enumerate(notes):s.text(620 if mut=='old_tt' else 654,464+8*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',page_format='А1')
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0237.step',ROOT/'SPURV-0237.pdf')
