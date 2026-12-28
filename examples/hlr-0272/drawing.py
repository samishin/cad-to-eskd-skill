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
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont("Drawing",str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(841*U,594*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ");self.events=[]
def F(q):return(150+q[0],172-q[1])
def T(q):return(150+q[0],296-q[1])
def Rv(q):return(52+q[0],172-q[1])
def E(q):return(330+q[0],166-q[1])
def NA(q):return(610+q[0],135-q[1])
def SA(q):return(185+2*q[0],450-2*q[1])
def H(q):return(385+q[0],305-q[1])
def NB(q):return(590+q[0],296-q[1])
def SB(q):return(410+2*q[0],520-2*q[1])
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
    projection(s,{'sharp':g['section'],'silhouette':[]},fn)
def mark(s,centre,tangent,direction,text,mut):
    a,b=add(centre,tangent,-3),add(centre,tangent,3);s.line(a,b,.8)
    if mut=='wrong_cut' and text=='Б':direction=tuple(-v for v in direction)
    tail=add(centre,direction,-10);s.line(tail,centre,.22);s.arrow(*centre,*direction)
    x,y=add(centre,direction,-19);s.text(x,y+3,text,7)
def viewmark(s,tip,tail,lab):
    s.line(tail,tip,.22);s.arrow(*tip,*unit(sub(tip,tail)));s.text(tail[0]+(-8 if lab=='Д' else 3),tail[1]+(3 if lab=='Д' else -5),lab,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def located(s,tip,el,end,lab):
    s.line(tip,el,.22);s.line(el,end,.22);s.c.circle(*s.p(*tip),.58*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,lab,3.5)
def table(s,mut):
    xx=[651,674,695,742,788,836];yy=[354,364,374,384,394,404]
    s.rect(xx[0],yy[0],xx[-1],yy[-1],.6)
    for x in xx[1:-1]:s.line((x,yy[0]),(x,yy[-1]),.22)
    for y in yy[1:-1]:s.line((xx[0],y),(xx[-1],y),.22)
    rows=[['Отв.','Точка','X','Y','Z'],['А','А1','20','0','14'],['А','А2','30','28','50'],['Б','Б1','80','20','15'],['Б','Б2','52','60','25']]
    if mut=='wrong_table':rows[2][3]='29'
    if mut=='swap_table':rows[1],rows[3]=rows[3],rows[1]
    for j,row in enumerate(rows):
        for i,k in enumerate(row):s.text((xx[i]+xx[i+1])/2,yy[j]+7,k,3.5)
    s.text(742,346,'Координаты осей, мм',5)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();f,t,r,e,na,sa,h,nb,sb=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0272 Блок измерительный учебный');s.rect(20,5,836,589,.6)
    for fn,g in [(F,f),(T,t),(Rv,r),(E,e),(NA,na),(H,h),(NB,nb if mut!='wrong_normal' else na)]:projection(s,g,fn)
    cut(s,sa,SA,mut);cut(s,sa if mut=='swap_sections' else sb,SB,mut)
    s.hd(150,230,191,172,172,'80±0,1');s.vd(245,122,172,230,230,'50±0,1');s.hd(52,112,191,172,172,'60±0,1')
    s.text(372,88,'В',7);s.text(385,233,'Г',7);s.text(630,78,'Д',7);s.text(640,222,'Е',7)
    s.text(240,354,'А-А (2:1)',7);s.text(510,389,'Б-Б (2:1)',7)
    # First auxiliary viewing directions are horizontal, hence true on the top projection.
    for p,q,tip,lab in [(A0,A1,(245,301),'В'),(B0,B1,(245,230),'Г')]:
        d,h0,n=axes(p,q);direction=(-n.x,n.y);viewmark(s,tip,add(tip,direction,-16),lab)
    # First auxiliary views show the bore axes in true length; the perpendicular removed section line is real.
    for p,q,fn,scale,lab,lab2 in [(A0,A1,E,65,'А','Д'),(B0,B1,H,42,'Б','Е')]:
        d,h0,n=axes(p,q);mid=(p+q)*.5;u=fn((mid.dot(h0),mid.z));dire=(math.hypot(d.x,d.y),-d.z);tang=(-dire[1],dire[0])
        for sign in (-1,1):mark(s,add(u,tang,scale*sign),tang,dire,lab,mut)
        start=fn((p.dot(h0),p.z));finish=fn((q.dot(h0),q.z));draw_center(s,add(start,dire,-3),add(finish,dire,3),anchors=[u]);viewmark(s,add(start,dire,-14),add(start,dire,-30),lab2)
    for p,q,fn,scale,rad in [(A0,A1,NA,1,4),(B0,B1,NB,1,5),(A0,A1,SA,2,4),(B0,B1,SB,2,5)]:
        d,h0,n=axes(p,q);N,X,Y=basis((-d).toTuple(),n.toTuple());mid=(p+q)*.5;c=fn((mid.dot(X),mid.dot(Y)));r=rad*scale+3
        draw_center(s,(c[0]-r,c[1]),(c[0]+r,c[1]),anchors=[c],solid=scale==1);draw_center(s,(c[0],c[1]-r),(c[0],c[1]+r),anchors=[c],solid=scale==1)
    # Coordinates of hole centre intersections with the actual physical faces; ordered labels.
    for tip,el,end,lab in [(F((20,14)),(137,108),(113,108),'А1'),(T((30,28)),(205,213),(230,213),'А2'),(Rv((20,15)),(78,110),(103,110),'Б1')]:
        located(s,tip,el,end,lab)
    d,h0,n=axes(B0,B1);located(s,H((B1.dot(h0),B1.z)),(419,242),(449,242),'Б2')
    # Dimension circular bore cross sections (not apparent ellipse diameters on principal views).
    for p,q,fn,rad,lab,angle,el,end,ra,el2 in [(A0,A1,SA,8,'⌀8±0,05',145,(133,368),(91,368),'Ra 1,6',(335,362)),(B0,B1,SB,10,'⌀10±0,05',45,(618,405),(646,405),'Ra 3,2',(621,535))]:
        d,h0,n=axes(p,q);N,X,Y=basis((-d).toTuple(),n.toTuple());mid=(p+q)*.5;c=fn((mid.dot(X),mid.dot(Y)))
        tip=pol(c,rad,angle);s.leader(tip,el,end,lab)
        rough(s,pol(c,rad,20 if fn==SA else 300),el2,ra)
    table(s,mut)
    # Separate coordinate direction legend, no fake axes or dimensions on ellipse.
    s.text(690,419,'X — вправо; Y — назад; Z — вверх.',3.5,False)
    notes=['1. Начало координат — левый передний','    нижний угол блока.','2. Координаты центров на гранях —','    по таблице. 0 и габарит задают грань.','    Остальные координаты ±0,1.','3. Сечения А-А и Б-Б выполнены через','    середины осей отверстий.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
    if mut=='wrong_note':notes[5]='3. Сечения выполнены по торцам.'
    for j,k in enumerate(notes):s.text(654,450+j*9,k,3.3,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0272',name=R['name'],material='',scale='1:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0272.step',ROOT/'SPURV-0272.pdf')
