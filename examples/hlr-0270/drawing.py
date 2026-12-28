from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont("Drawing",str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(841*U,594*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ");self.events=[]
def T(q):return(145+2*q[0],142-2*q[1])
def G(q):return(355+2*q[0],218-2*q[1])
def D(q):return(640+2*q[0],218-2*q[1])
def A(q):return(180+2*q[0],438-2*q[1])
def B(q):return(465+2*q[0],438-2*q[1])
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1800,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,centre,tangent,direction,text,mut):
    a,b=add(centre,tangent,-3),add(centre,tangent,3);s.line(a,b,.8)
    if mut=='wrong_cut' and text=='Б':direction=tuple(-v for v in direction)
    tail=add(centre,direction,-10);s.line(tail,centre,.22);s.arrow(*centre,*direction)
    x,y=add(centre,direction,-19);s.text(x,y+3,text,7)
def viewmark(s,tip,tail,lab):
    s.line(tail,tip,.22);s.arrow(*tip,*unit(sub(tip,tail)));s.text(tail[0]+(8 if tail[0]!=tip[0] else 0),tail[1]-5,lab,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,g,d,a,b=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0270 Катушка с бобышками');s.rect(20,5,836,589,.6)
    for fn,data in ((T,t),(G,g),(D,d if mut!='swap_views' else g)):projection(s,data,fn)
    cut(s,a,A,mut);cut(s,a if mut=='swap_cuts' else b,B,mut)
    s.text(355,66,'В',7);s.text(640,66,'Г',7);s.text(180,276,'А-А',7);s.text(465,276,'Б-Б',7)
    for x in (74,225):mark(s,(x,142),(1,0),(0,-1),'А',mut)
    for y in (58,213):mark(s,(145,y),(0,1),(-1,0),'Б',mut)
    viewmark(s,(238,142),(254,142),'В');viewmark(s,(145,45),(145,27),'Г')
    for fn,z in ((G,22),(D,42),(A,22),(B,42)):
        x,y=fn((0,0));draw_center(s,(x,y-138),(x,y+(2 if fn==A else 8)),anchors=[fn((0,z))])
    for c,r in ((G((0,22)),18),(D((0,42)),16)):
        draw_center(s,(c[0]-r-5,c[1]),(c[0]+r+5,c[1]),anchors=[c])
    for fn,z,r in ((A,22,36),(B,42,38)):
        x,y=fn((0,z));draw_center(s,(x+36,y),(x+2*r+7,y),anchors=[(x+2*r-2,y)])
    draw_center(s,(75,142),(229,142),anchors=[T((0,0))]);draw_center(s,(145,58),(145,212),anchors=[T((0,0))])
    # Azimuth on the projection: radial axes used as extension, not dimension lines.
    s.arc(145,142,41,0,90,.22)
    s.arrow(*pol((145,142),41,0),0,1);s.arrow(*pol((145,142),41,90),-1,0)
    z=pol((145,142),47,45);s.c.saveState();s.c.translate(*s.p(*z));s.c.rotate(-45);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'90°±0,5°');s.c.restoreState()
    # Actual end views of the two circular pad bosses.
    for fn,z,rads,places in [(G,22,(18,12,8),[(137,(320,128),(280,128)),(220,(304,186),(268,186)),(55,(387,134),(427,134))]),(D,42,(16,10,6),[(140,(600,85),(560,85)),(230,(592,146),(552,146)),(30,(675,112),(717,112))])]:
        c=fn((0,z));labels=('⌀18±0,1','⌀12±0,1','⌀8±0,05') if fn==G else ('⌀16±0,1','⌀10±0,1','⌀6±0,05')
        for r,(ang,el,end),lab in zip(rads,places,labels):s.leader(pol(c,r,ang),el,end,lab)
    # Base geometry on A-A.
    s.hd(120,240,290,310,310,'⌀60±0,1')
    s.hd(136,224,459,422,422,'⌀44±0,1')
    s.hd(160,200,448,438,438,'⌀20±0,05')
    s.vd(95,310,438,120,120,'64±0,1')
    s.vd(110,310,326,120,120,'8±0,1');s.vd(110,422,438,120,120,'8±0,1')
    s.vd(320,394,438,252,240,'22±0,1')
    s.hd(145,217,232,218,160,'36±0,1')
    # A counterbore depth and total blind depth measured from end face.
    s.hd(228,252,350,386,382,'12±0,1')
    s.line((244,382),(244,360),.22);s.line((252,382),(252,360),.22);s.line((237,362),(278,362),.22);s.arrow(244,362,1,0);s.arrow(252,362,-1,0);s.text(267,360.5,'4±0,1',3.5)
    rough(s,B((10,20)),(447,485),'Ra 1,6')
    rough(s,A((28,18)),(274,415),'Ra 3,2')
    # B independent height, radial length and blind depths.
    s.vd(610,354,438,541,525,'42±0,1')
    s.hd(465,541,457,446,370,'38±0,1')
    s.hd(513,541,294,348,344,'14±0,1')
    s.line((535,344),(535,309),.22);s.line((541,344),(541,309),.22);s.line((528,311),(564,311),.22);s.arrow(535,311,1,0);s.arrow(541,311,-1,0);s.text(555,309.5,'3±0,1',3.5)
    rough(s,B((30,39)),(562,390),'Ra 3,2')
    # Reference remaining wall along each centreline. Avoid treating this as pressure/minimum-wall certification.
    notes=['1. Расточки бобышек глухие,','    не сообщаются с осевым отверстием.','2. Дно расточек плоское по модели STEP.','3. От дна каждой расточки до осевого','    отверстия по оси расточки 14*.','    * Размер для справок.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
    if mut=='wrong_note':notes[0]='1. Расточки сообщаются.'
    for j,k in enumerate(notes):s.text(654,459+j*9,k,3.3,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0270.step',ROOT/'SPURV-0270.pdf')
