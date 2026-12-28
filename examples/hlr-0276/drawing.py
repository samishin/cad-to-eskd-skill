from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont("Drawing",str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(841*U,594*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ");self.events=[]
def F(q):return(100+2*q[0],110-2*q[1])
def T(q):return(100+2*q[0],318-2*q[1])
def A(q):return(455+5*q[0],145-5*q[1])
def B(q):return(455+2*q[0],330-2*q[1])
def C(q):return(650+2*q[0],330-2*q[1])
def D(q):return(100+2*q[0],480-2*q[1])
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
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
    projection(s,{'sharp':g['section'],'silhouette':[]},fn)
def mark(s,centre,tangent,direction,text,mut):
    a,b=add(centre,tangent,-3),add(centre,tangent,3);s.line(a,b,.8)
    if mut=='wrong_cut' and text=='Б':direction=tuple(-v for v in direction)
    tail=add(centre,direction,-10);s.line(tail,centre,.22);s.arrow(*centre,*direction)
    x,y=add(centre,direction,-19);s.text(x,y+3,text,7)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();f,t,a,b,c,d=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0276 Кожух с открытым фальцем');s.rect(20,5,836,589,.6)
    projection(s,f,F);projection(s,t,T);cut(s,a,A,mut);cut(s,c if mut=='swap_sections' else b,B,mut);cut(s,c,C,mut);cut(s,d,D,mut)
    s.text(600,95,'А-А (5:1)',7);s.text(515,290,'Б-Б',7);s.text(710,290,'В-В',7);s.text(200,425,'Г-Г',7)
    for x,lab in ((140,'А'),(210,'Б'),(260,'В')):
        for y in (184,340):mark(s,(x,y),(0,1),(-1,0),lab,mut)
    for x in (88,322):mark(s,(x,258),(1,0),(0,-1),'Г',mut)
    s.hd(100,190,170,156,156,'45±0,1');s.hd(190,230,170,134,134,'20±0,1')
    s.vd(350,198,218,300,310,'10±0,1');s.vd(350,218,298,310,310,'40±0,1')
    # Enlarged true cross section of open return, with nominal gap as reference.
    s.hd(455,755,119,135,135,'60±0,1')
    s.vd(408,160,240,430,430,'16±0,1')
    s.vd(486,200,240,470,470,'8±0,1')
    s.line((440,218),(460,218),.22);s.arrow(440,218,-1,0);s.arrow(460,218,1,0);s.dtext(450,216.4,'4*' if mut!='wrong_gap' else '2*')
    s.leader(A(radial((0,-3),3,135)),(392,125),(354,125),'R3±0,1')
    s.leader(A(radial((-1,-19),2,270)),(500,266),(540,266),'R2±0,1')
    # Physical short-thickness dimension, no fictitious thickness or flat pattern.
    s.line((755,135),(777,135),.22);s.line((755,145),(777,145),.22);s.line((775,126),(775,154),.22);s.arrow(775,135,0,1);s.arrow(775,145,0,-1)
    s.line((775,154),(812,154),.22);s.text(793.5,152.5,'2±0,1',3.5)
    s.vd(425,336,354,445,445,'9±0,1')
    s.vd(620,336,368,640,640,'16±0,1')
    s.hd(100,300,462,476,476,'100±0,1')
    s.vd(330,486,510,310,310,'12±0,1')
    s.leader(D(radial((100,-3),3,45)),(352,447),(392,447),'R3±0,1')
    notes=['1. Загибы основания к стенкам —','    90°±0,5°; возврат А-А — 180°±0,5°.','2. Возврат открыт, 4* — зазор.','    * Размер для справок.','3. Размеры сформированной детали.','    Развертка и технология не заданы.','4. Материал не задан.','5. Учебный лист. Не для производства.']
    if mut=='wrong_note':notes[1]='    90°±0,5°; возврат А-А — 90°±0,5°.'
    for j,k in enumerate(notes):s.text(654,459+j*9,k,3.3,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0276',name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0276.step',ROOT/'SPURV-0276.pdf')
