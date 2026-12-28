from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(841*U,594*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ');self.events=[]
def T(q):return(230+2*q[0],370-2*q[1])
def G(q):return(600+2*q[0],370-2*q[1])
def A(q):return(230+2*q[0],175-2*q[1])
def B(q):return(600+2*q[0],175-2*q[1])
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut):
    lp=closed_loops(g['section']);path=s.c.beginPath()
    for loop in lp:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1200,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    projection(s,{'sharp':g['section'],'silhouette':[]} if mut=='removed_only' else g['full'],fn)
def mark(s,c,d,lab):
    s.line((c[0]-3,c[1]),(c[0]+3,c[1]),.8);tail=add(c,d,-10);s.line(tail,c,.22);s.arrow(*c,*d);x,y=add(c,d,-18);s.text(x,y+3,lab,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def angle(s,c,r,st,en,lab,at):
    s.arc(*c,r,st,en-st,.22)
    for th,n in ((st,-1),(en,1)):
        z=math.radians(th);s.arrow(*pol(c,r,th),-n*math.sin(z),-n*math.cos(z));s.line(pol(c,88,th),pol(c,r+2,th),.22)
    s.text(*at,lab,3.5)
def section_mark(s,c,t,d,lab):
    s.line(add(c,t,-3),add(c,t,3),.8);tail=add(c,d,-10);s.line(tail,c,.22);s.arrow(*c,*d);x,y=add(c,d,-18);s.text(x,y+3,lab,7)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,g,a,b=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0291 Кольцо с секторными уступами');s.rect(20,5,836,589,.6)
    cut(s,a,A,mut);projection(s,t,T);projection(s,t if mut=='wrong_bottom' else g,G);cut(s,a if mut=='swap_cuts' else b,B,mut);s.text(230,44,'А-А',7);s.text(600,82,'Б-Б',7);s.text(600,265,'В',7)
    draw_center(s,(230,99),(230,180),anchors=[(230,131),(230,167)])
    for c in (230,600):
        draw_center(s,(c,275),(c,465),anchors=[(c,370)])
        draw_center(s,(c-94,370),(c+94,370),anchors=[(c,370)])
    for x in (100,360):section_mark(s,(x,370),(1,0),(0,1) if mut=='wrong_cut' else (0,-1),'А')
    for y in (246,494):section_mark(s,(306,y),(0,1),(-1,0),'Б')
    s.hd(142,318,232,175,175,'Ø88±0,1')
    s.hd(190,270,188,175,175,'Ø40±0,1')
    s.hd(182,278,202,175,175,'Ø48±0,1')
    s.hd(174,286,216,175,175,'Ø56±0,1')
    s.hd(142,160,91,113,113,'9±0,1' if mut!='swap_widths' else '13±0,1')
    s.hd(292,318,66,119,131,'13±0,1' if mut!='swap_widths' else '9±0,1')
    s.hd(296,318,80,119,131,'11±0,1')
    s.vd(113,131,175,142,142,'22±0,1')
    s.vd(125,113,131,142,142,'9±0,1' if mut!='swap_heights_text' else '6±0,1')
    s.vd(345,119,131,318,318,'6±0,1' if mut!='swap_heights_text' else '9±0,1')
    s.line((174,167),(92,167),.22);s.line((174,175),(92,175),.22);s.line((94,161),(94,181),.22);s.arrow(94,167,0,1);s.arrow(94,175,0,-1);s.dtext(92.2,155,'4±0,1',True)
    s.hd(594,606,102,119,119,'6±0,1',short=True)
    angle(s,(230,370),111,-40,40,'60°±0,5°' if mut=='swap_angles' else '80°±0,5°',(355,341))
    angle(s,(230,370),111,150,210,'80°±0,5°' if mut=='swap_angles' else '60°±0,5°',(104,341))
    rough(s,(149,113),(95,73),'Ra 1,6' if mut=='swap_ra' else 'Ra 3,2');rough(s,(294,119),(365,96),'Ra 3,2' if mut=='swap_ra' else 'Ra 1,6')
    # Opposite end seen from below, explicitly identified by arrow V.
    s.line((600,205),(600,185),.22);s.arrow(600,185,0,-1);s.text(600,216,'В',7)
    notes=['1. Биссектрисы секторов в плоскости', '    А-А, направлены противоположно.', '2. Вырез посередине сектора 80°.', '3. Внутренняя кольцевая проточка', '    открыта с противоположного торца.', '4. Материал, технология не заданы.', '5. Учебный лист. Не для производства.']
    for j,k in enumerate(notes):s.text(654,467+j*9,k,3.3,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0291',name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0291.step',ROOT/'SPURV-0291.pdf')
