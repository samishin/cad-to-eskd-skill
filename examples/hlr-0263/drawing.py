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
def T(q):return(190+2*q[0],175-2*q[1])
def A(q):return(190+2*q[0],337-2*q[1])
def B(q):return(190+2*q[0],465-2*q[1])
def C(q):return(605+5*q[0],320-5*q[1])
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut,removed=False):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1800,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    projection(s,{'sharp':g['section'],'silhouette':[]} if removed else g['full'],fn)
def mark(s,centre,tangent,direction,text,mut):
    # Cut line thick segment along cutting plane; arrow looks onto section.
    a,b=add(centre,tangent,-3),add(centre,tangent,3);s.line(a,b,.8)
    if mut=='wrong_cut' and text=='Б':direction=tuple(-v for v in direction)
    tail=add(centre,direction,-10);s.line(tail,centre,.22);s.arrow(*centre,*direction)
    x,y=add(centre,direction,-19);s.text(x,y+3,text,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,a,b,c=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0263 Кольцо с торцевой насечкой');s.rect(20,5,836,589,.6)
    for r in (24,44,72,80):s.circle(190,175,r,.6)
    for i in range(16):
        th=i*22.5
        if mut=='missing_radial' and i==5:continue
        if mut=='shift_radial' and i==5:th+=3
        s.line(pol((190,175),44,th),pol((190,175),72,th),.6)
    # Centre lines avoid coinciding with the radial contours: separate visible intervals.
    for a0,b0 in [((104,175),(116,175)),((148,175),(232,175)),((264,175),(276,175)),((190,89),(190,101)),((190,133),(190,217)),((190,249),(190,261))]:
        draw_center(s,a0,b0,anchors=[(190,175)] if min(a0[0],b0[0])<=190<=max(a0[0],b0[0]) and min(a0[1],b0[1])<=175<=max(a0[1],b0[1]) else [])
    for x in (94,286):mark(s,(x,175),(1,0),(0,-1),'А',mut)
    th=math.radians(22.5);tang=(math.cos(th),-math.sin(th));direction=(-math.sin(th),-math.cos(th))
    for sign in (-1,1):mark(s,add((190,175),tang,96*sign),tang,direction,'Б',mut)
    for y in (110,240):mark(s,(250,y),(0,1),(-1,0),'В',mut)
    cut(s,a,A,mut);cut(s,a if mut=='false_valley' else b,B,mut);cut(s,c,C,mut,mut!='full_tangent')
    s.text(190,278,'А-А',7);s.text(190,408,'Б-Б',7);s.text(605,220,'В-В (5:1)',7)
    for fn in (A,B):draw_center(s,(190,fn((0,13))[1]-8),(190,fn((0,0))[1]+(2 if fn==A else 8)),anchors=[fn((0,4))])
    # Diameter sizes on actual crest cut and separate valley cut to avoid clutter.
    s.hd(110,270,367,337,337,'⌀80±0,1')
    s.hd(166,214,350,337,337,'⌀24±0,05')
    s.hd(146,234,300,311,311,'⌀44±0,1')
    s.hd(118,262,292,311,311,'⌀72±0,1')
    s.vd(95,321,337,110,110,'8±0,1')
    s.vd(287,311,337,262,270,'13±0,1')
    rough(s,B((-25,0)),(170,492),'Ra 1,6')
    rough(s,B((12,4)),(149,422),'Ra 3,2')
    # 45° equal angular pitch between actual radial crests 45° and 90°.
    for t0 in (45,90):s.line(pol((190,175),72,t0),pol((190,175),108,t0),.22)
    s.arc(190,175,101,45,45,.22)
    for t0,n in ((45,-1),(90,1)):
        z=math.radians(t0);s.arrow(*pol((190,175),101,t0),-n*math.sin(z),-n*math.cos(z))
    z=pol((190,175),104,67.5);s.c.saveState();s.c.translate(*s.p(*z));s.c.rotate(-22.5);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'45°±0,2°');s.c.restoreState()
    s.leader(pol((190,175),59,135),(102,71),(65,71),'8 гребней',3.5)
    # Actual tangential removed section plane location x=30 from axis, dimension at top view bottom.
    s.hd(190,250,265,261,240,'30*',short=False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    notes=['1. Восемь гребней расположены равномерно.','    Впадины — посередине углового шага.','2. Скаты прямолинейны в сечениях,','    перпендикулярных радиусу гребня.','    Геометрия скатов задана моделью STEP.','3. Материал, технология не заданы.','4. * Размер для справок.','5. Учебный лист. Не для производства.']
    if mut=='wrong_note':notes[0]='1. Семь гребней расположены равномерно.'
    for j,k in enumerate(notes):s.text(654,459+j*9,k,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0263.step',ROOT/'SPURV-0263.pdf')
