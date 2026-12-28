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
        self.w,self.h=594,420;pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(594*U,420*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ');self.events=[]
def T(q):return(240+2*q[0],285-2*q[1])
def A(q):return(240+2*q[0],156-2*q[1])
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
        for k in range(-400,1200,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,{'sharp':g['section'],'silhouette':[]} if mut=='removed_only' else g['full'],fn)
def mark(s,c,d,lab):
    s.line((c[0]-3,c[1]),(c[0]+3,c[1]),.8);tail=add(c,d,-10);s.line(tail,c,.22);s.arrow(*c,*d);x,y=add(c,d,-18);s.text(x,y+3,lab,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def angle(s,c,r,st,en,lab,at):
    s.arc(*c,r,st,en-st,.22)
    for th,n in ((st,-1),(en,1)):
        z=math.radians(th);s.arrow(*pol(c,r,th),-n*math.sin(z),-n*math.cos(z));s.line(pol(c,84,th),pol(c,r+2,th),.22)
    s.text(*at,lab,3.5)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,a=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0287 Оправа секторная');s.rect(20,5,589,415,.6)
    cut(s,a,A,mut);projection(s,t,T);s.text(240,48,'А-А',7)
    draw_center(s,(240,80),(240,106),anchors=[]);draw_center(s,(240,117),(240,161),anchors=[(240,140)])
    draw_center(s,(240,194),(240,375),anchors=[(240,285)])
    draw_center(s,(150,285),(330,285),anchors=[(240,285)])
    for x in (109,371):mark(s,(x,285),(0,1) if mut=='wrong_cut' else (0,-1),'А')
    s.hd(156,324,180,156,156,'Ø84±0,1')
    s.hd(212,268,168,156,156,'Ø28±0,1')
    s.line((188,115),(292,115),.22);s.arrow(188,115,-1,0);s.arrow(292,115,1,0);s.dtext(240,113.4,'Ø52±0,1')
    s.hd(180,300,65,90,98,'Ø60±0,1')
    s.vd(355,108,156,324,324,'24±0,1')
    s.vd(365,98,108,324,324,'5±0,1' if mut!='swap_heights_text' else '9±0,1')
    s.vd(130,90,108,156,156,'9±0,1' if mut!='swap_heights_text' else '5±0,1')
    s.vd(139,140,156,212,212,'8±0,1')
    s.vd(117,116,140,188,212,'12±0,1')
    angle(s,(240,285),103,-30,30,'70°±0,5°' if mut=='swap_angles' else '60°±0,5°',(355,261))
    angle(s,(240,285),103,145,215,'60°±0,5°' if mut=='swap_angles' else '70°±0,5°',(124,261))
    
    rough(s,(170,90),(102,74),'Ra 1,6' if mut=='swap_ra' else 'Ra 3,2');rough(s,(310,98),(341,75),'Ra 3,2' if mut=='swap_ra' else 'Ra 1,6')
    notes=['1. Внутренний проход: конус 90°*.', '2. Биссектрисы секторов в плоскости', '    А-А, направлены противоположно.', '3. * Размер для справок.', '4. Ø60 относится к двум секторам.', '5. Материал, технология не заданы.', '6. Учебный лист. Не для производства.']
    for j,k in enumerate(notes):s.text(405,284+j*9,k,3.3,False)
    general_finish(s,tip=(518,29),bracket_tip=(574,27),value='Ra 6,3',brackets=(562,587,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0287',name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А2');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0287.step',ROOT/'SPURV-0287.pdf')
