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
def T(q):return(110+2*q[0],185-2*q[1])
def A(q):return(110+2*q[0],340-2*q[1])
def B(q):return(110+2*q[0],475-2*q[1])
def C(q):return(460+5*q[0],385-5*q[1])
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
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
    projection(s,g['full'],fn)
def mark(s,x,y,t,n):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-9*n),(x,y),.22);s.arrow(x,y,0,n);s.text(x,y-20*n,t,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def intervals(L):
    n=max(1,round((L-10)/15.3));k=L/(10+n*15.3);t=0;out=[]
    for i in range(n):out.extend(((t,t+10*k),(t+12*k,t+13.3*k)));t+=15.3*k
    out.append((t,L));return out
def dash(s,a,b,mut):
    L=math.dist(a,b);n=unit(sub(b,a))
    if mut=='solid_zone':s.line(a,b,.4);return
    for u,v in intervals(L):s.line(tuple(x+y*u for x,y in zip(a,n)),tuple(x+y*v for x,y in zip(a,n)),.22 if mut=='thin_zone' else .4)
def dot(s,tip,el,end,lab):
    s.line(tip,el,.22);s.line(el,end,.22);s.c.circle(*s.p(*tip),.58*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,lab,5)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,a,b,c=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0250 Направляющая учебная')
    s.rect(20,5,836,589,.6)
    projection(s,t,T);cut(s,a,A,mut);cut(s,b,B,mut);projection(s,t if mut=='false_aux' else c,C)
    s.hd(110,270,205,185,185,'80±0,1');s.vd(88,85,185,110,110,'50±0,1')
    s.hd(110,130,220,185,173,'10±0,1');s.hd(130,170,220,173,173,'20±0,1')
    s.hd(110,202,58,85,97,'46±0,1');s.hd(202,250,58,97,97,'24±0,1')
    s.vd(306,141,173,170,170,'16±0,1');s.vd(321,173,185,170,270,'6±0,1')
    s.vd(290,97,125,250,250,'14±0,1');s.vd(306,85,97,270,250,'6±0,1')
    for x in (100,340):mark(s,x,157,'А',1 if mut=='wrong_cut' else -1);mark(s,x,111,'Б',-1)
    s.text(190,251,'А-А',7);s.text(190,388,'Б-Б',7)
    s.vd(94,324,340,110,110,'8±0,1');s.vd(77,312,340,130,110,'14±0,1');s.vd(290,272,340,170,270,'34±0,1')
    s.vd(90,431,475,202,110,'22±0,1');s.vd(284,455,475,250,270,'10±0,1')
    rough(s,A((16,20)),(115,265),'Ra 1,6')
    rough(s,B((55,17.5)),(220,410),'Ra 3,2')
    tip=A((24,28));el=(tip[0]-19,tip[1]-19);s.line(el,tip,.22);s.arrow(*tip,*unit(sub(tip,el)));s.text(el[0]+2,el[1]-10,'В',7)
    s.text(615,109,'В (5:1)',7)
    s.text(615,122,'Дополнительный вид',5)
    x0=C((24*D,6))[0]; y0=C((0,6))[1]
    x=x0+25;y=y0-20;w=90;h=40
    if mut=='shift_zone':x+=5
    if mut=='mirror_zone':y-=20
    if mut=='wrong_face':x,y=690,205
    rect=[(x,y-h),(x+w,y-h),(x+w,y),(x,y)]
    for i,(p,q) in enumerate(zip(rect,rect[1:]+rect[:1])):
        if not(mut=='missing_zone' and i==1):dash(s,p,q,mut)
    s.hd(x0,x,365,y0,y,'5±0,2');s.hd(x,x+w,365,y,y,'18±0,2')
    s.vd(676,y-h,y,x+w,x+w,'8±0,2');s.vd(676,y,y0,x+w,x0+100*math.sqrt(2),'4±0,2')
    dot(s,(x+36,y-14) if mut!='dot_outside' else (x0-7,y-14),(600,255),(570,255),'Г')
    dot(s,C((51,37)),(786,146),(822,146),'Д')
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    notes=['1. Покрытие участка Г — Нб15','    по ГОСТ 9.306-85.','2. Покрывать только участок Г на виде В.','    Поверхность Д и остальные поверхности','    — без покрытия.','3. Размеры и шероховатость — до покрытия.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
    if mut=='wrong_code':notes[0]='1. Покрытие участка Г — Ц9'
    if mut=='wrong_stage':notes[5]='3. Размеры и шероховатость — после покрытия.'
    for j,k in enumerate(notes):s.text(654,460+j*9,k,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0250.step',ROOT/'SPURV-0250.pdf')
