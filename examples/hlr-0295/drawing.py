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
def T(q):return(70+2*q[0],480-2*q[1])
def A(q):return(70+2*q[0],170-2*q[1])
def B(q):return(680+2*q[0],170-2*q[1])
def C(q):return(470+2*q[0],432-2*q[1])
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
def table(s,mut):
    # Closed coordinate contour, local origin and axes are physically shown on the top view.
    x=[420,490,545,600,655,710,800]; y=208;rh=8
    for a in x:s.line((a,y),(a,y+9*rh),.22)
    for i in range(10):s.line((x[0],y+i*rh),(x[-1],y+i*rh),.22)
    rows=[['Вершина','u1, мм','v1, мм','u2, мм','v2, мм','Обход']]
    for i in range(8):
        a=POL1[i] if i<len(POL1) else ('-','-');b=POL2[i];rows.append([str(i+1),*(str(v) for v in a),*(str(v) for v in b),'По порядку' if i==0 else ''])
    if mut=='swap_table':rows[2][1],rows[2][2]=rows[2][2],rows[2][1]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            if v:s.text((x[i]+x[i+1])/2,y+j*rh+5.8,v,3.5)
    s.text(420,198,'Учебная таблица координат контуров П1 и П2 (±0,1 мм)',3.5,False)
    for j,txt in enumerate(['П1: начало (38; 32), угол оси u1 к +X 0°±0,5°.', 'П2: начало (108; 68), угол оси u2 к +X -30°±0,5°.', 'X вправо, Y вверх; начало — левый нижний угол плиты.', 'Координаты начал ±0,1 мм. Контуры замкнуты.', 'Полный контур П1 задан под нависающей полкой.']):s.text(420,288+j*7,txt,3.5,False)
def axes(s,c,ang,idx):
    a=math.radians(ang);u=(math.cos(a),-math.sin(a));v=(-math.sin(a),-math.cos(a));
    for d,lab in ((u,'u'+str(idx)),(v,'v'+str(idx))):
        t=add(c,d,10);s.line(c,t,.22);s.arrow(*t,*d);p=add(c,d,17);p=add(c,d,12) if lab[0]=='v' and idx==1 else p; p=add(p,(1,0),4) if lab[0]=='v' and idx==1 else p;s.text(*p,lab,3.5)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,a,b,c=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0295 Плита с наклонными карманами');s.rect(20,5,836,589,.6)
    projection(s,t,T);cut(s,a,A,mut);cut(s,a if mut=='swap_cuts' else b,B,mut);cut(s,c,C,mut);s.text(220,43,'А-А',7);s.text(640,43,'Б-Б',7);s.text(570,328,'В-В',7)
    for x in (56,384):section_mark(s,(x,416),(1,0),(0,1) if mut=='wrong_cut' else (0,-1),'А')
    d=(.5,-math.sqrt(3)/2);dd=(math.sqrt(3)/2,.5)
    for u in (-96,75):section_mark(s,add(T((108,68)),dd,u*2),dd,d,'Б')
    for y in (263,497):section_mark(s,(146,y),(0,1),(-1,0),'В')
    axes(s,T((38,32)),0,1);axes(s,T((108,68)),-30,2)
    s.hd(70,370,189,170,170,'150±0,1');s.vd(40,280,480,70,70,'100±0,1');s.vd(42,98,170,70,70,'36±0,1')
    # True floor-height / step geometry addressed explicitly by local axis in TT.
    s.hd(96,196,76,98,98,'50*');s.hd(640,720,76,98,98,'40*')
    # C-C: z=36→28 roof (8 mm) and v=10→15 (5 mm); only reference dimensions.
    # actual C origin x=470, y→x, v=10 at y42: x554; v15 at y47: x564.
    s.hd(554,564,341,360,376,'5*',short=True)
    s.hd(504,564,351,360,376,'30*')
    # True width of P2 across its local v direction, reference only.
    c2=T((108,68));du=(math.sqrt(3)/2,.5);dv=(.5,-math.sqrt(3)/2);mid=add(c2,du,60);pa=add(mid,dv,-24);pb=add(mid,dv,24)
    s.line(pa,pb,.22);s.arrow(*pa,*tuple(-q for q in dv));s.arrow(*pb,*dv)
    for sign in (-1,1):s.line(add(add(c2,du,32),dv,24*sign),add(add(mid,du,2),dv,24*sign),.22)
    label=add(mid,du,-1.6);s.c.saveState();s.c.translate(*s.p(*label));s.c.rotate(60);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'24*');s.c.restoreState()
    s.vd(547,360,376,554,554,'8*')
    for tip,el,val in [(A((23,10+10*math.tan(math.radians(15)))),(100,58),'Ra 1,6'),(A((54,10+41*math.tan(math.radians(15))+4)),(209,57),'Ra 1,6'),(B((-14,17+6*math.tan(math.radians(10)))),(608,58),'Ra 3,2'),(B((12,12+32*math.tan(math.radians(10)))),(725,58),'Ra 3,2')]:rough(s,tip,el,('Ra 3,2' if val=='Ra 1,6' else 'Ra 1,6') if mut=='swap_ra' else val)
    table(s,mut)
    notes=['1. П1: z=10±0,1 при u1=-25. Наклон','    обеих плоскостей дна 15°±0,5° вдоль +u1.', '    Ступень +4±0,1 при u1=7±0,1 по росту u1.', '2. П2: z=17±0,1 при u2=-20. Наклон','    обеих плоскостей дна 10°±0,5° вдоль +u2.', '    Ступень -5±0,1 при u2=-6±0,1 по росту u2.', '3. П1: полка от v1=10±0,1; низ z=28±0,1.', '4. z от нижней плоскости плиты; углы к ней.', '5. * Размеры для справок.', '6. Материал, технология не заданы.', '7. Для выпуска пересмотреть размерную схему.', '8. Учебный лист. Не для производства.']
    if mut=='swap_floor_text':notes[1],notes[4]=notes[4],notes[1]
    for j,k in enumerate(notes):s.text(654,441+j*8,k,3.5,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0295',name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0295.step',ROOT/'SPURV-0295.pdf')
