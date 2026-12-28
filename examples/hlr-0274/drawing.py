from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont("Drawing",str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(841*U,594*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ");self.events=[]
def T(q):return(110+2*q[0],255-2*q[1])
def G(q):return(480+2*q[0],111-2*q[1])
def A(q):return(110+2*q[0],454-2*q[1])
def B(q):return(470+2*q[0],454-2*q[1])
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
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def angle(s,c,r,st,en,lab,at):
    s.arc(*c,r,st,en-st,.22)
    for th,n in ((st,-1),(en,1)):
        z=math.radians(th);s.arrow(*pol(c,r,th),-n*math.sin(z),-n*math.cos(z))
    s.text(*at,lab,3.5)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,g,a,b=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0274 Призма двусторонняя');s.rect(20,5,836,589,.6)
    projection(s,t,T);projection(s,t if mut=='wrong_bottom' else g,G);cut(s,a,A,mut);cut(s,a if mut=='swap_cuts' else b,B,mut)
    s.text(576,86,'В',7);s.text(182,316,'А-А',7);s.text(566,316,'Б-Б',7)
    for y in (98,269):mark(s,(226,y),(0,1),(-1,0),'А',mut)
    for x in (98,315):mark(s,(x,195),(1,0),(0,-1),'Б',mut)
    s.hd(110,302,291,255,255,'96±0,1')
    s.vd(75,111,255,110,110,'72±0,1')
    s.vd(338,195,255,302,302,'30±0,1')
    s.hd(480,596,280,255,255,'58±0,1')
    s.vd(70,362,454,110,110,'46±0,1');s.vd(92,362,390,110,170,'14±0,1')
    s.vd(686,424,454,586,662,'15±0,1')
    angle(s,A((30,32)),19,45,135,'60°±0,5°' if mut=='swap_angle_text' else '90°±0,5°',(170,367))
    angle(s,B((58,15)),19,240,300,'90°±0,5°' if mut=='swap_angle_text' else '60°±0,5°',(586,450))
    for tip,el in [(A((19,43)),(125,340)),(A((41,43)),(216,340))]:rough(s,tip,el,'Ra 3,2' if mut=='swap_ra' else 'Ra 1,6')
    for tip,el in [(B((54,15-4*math.sqrt(3))),(535,495)),(B((62,15-4*math.sqrt(3))),(628,495))]:rough(s,tip,el,'Ra 1,6' if mut=='swap_ra' else 'Ra 3,2')
    s.line((206,482),(206,464),.22);s.arrow(206,464,0,-1);s.text(206,493,'В',7)
    notes=['1. V-пазы расположены на разных','    поверхностях одной детали.','2. Расстояние между вершинами','    в месте пересечения проекций 17*.','    * Размер для справок.','3. Материал, технология не заданы.','4. Учебный лист. Не для производства.']
    if mut=='wrong_note':notes[3]='    в месте пересечения проекций 7*.'
    for j,k in enumerate(notes):s.text(654,468+j*9,k,3.3,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0274',name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0274.step',ROOT/'SPURV-0274.pdf')
