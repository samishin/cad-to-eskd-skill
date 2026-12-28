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
def T(q):return(180+2*q[0],365-2*q[1])
def G(q):return(390+2*q[0],365-2*q[1])
def A(q):return(180+2*q[0],200-2*q[1])
def B(q):return(425+2.5*q[0],145-2.5*q[1])
def C(q):return(680+2.5*q[0],145-2.5*q[1])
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
def scaled_heading(s,x,y,t,suffix):
    a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)

def rough_shelf(s,tip,l,y,r,side,val):
    start=(l,y);end=(r,y);el=start if side=='left' else end;c=(l+4,y);h=3.5;H=8.75;short=(c[0]-h/math.sqrt(3),c[1]-h);long=(c[0]+H/math.sqrt(3),c[1]-H)
    s.line(start,end,.22);s.line(el,tip,.22);s.arrow(*tip,*unit(sub(tip,el)));s.line(short,c,.3);s.line(c,long,.3);s.line(long,(r-1,long[1]),.3);s.text(long[0]+1,long[1]+4.2,val,3.5,False)

def phase(s,fn,phi,label,at,mut):
    c=fn((0,0));d=math.radians(phi);target=pol(c,97.5/math.cos(d),phi);draw_center(s,c,target,anchors=[c]);r=115
    s.line(fn((39,0)),pol(c,r+2,0),.22);s.line(target,pol(c,r+2,phi),.22)
    s.arc(*c,r,0,phi,.22)
    for th,n in ((0,-1),(phi,1)):
        q=math.radians(th);s.arrow(*pol(c,r,th),-n*math.sin(q),-n*math.cos(q))
    s.text(*at,label,3.5)
def table(s,mut):
    x=[540,590,635,685,730,780,833];y=295;rh=10
    for a in x:s.line((a,y),(a,y+5*rh),.22)
    for i in range(6):s.line((x[0],y+i*rh),(x[-1],y+i*rh),.22)
    rows=[['Вершина','А: r','А: φ','Б: r','Б: φ','Ед.'],['1','23','-14°','24','-12°','мм; °'],['2','18','-7°','17,5','0°','мм; °'],['3','18','+7°','24','+12°','мм; °'],['4','23','+14°','-','-','мм; °']]
    if mut=='swap_table':rows[2][1],rows[2][3]=rows[2][3],rows[2][1]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((x[i]+x[i+1])/2,y+j*rh+6.6,v,3.5)
    s.text(540,285,'Учебные полярные координаты вершин (от оси)',3.5,False)
    for j,t in enumerate(['Профиль А: 6 повторов, шаг 60°.', 'Профиль Б: 8 повторов, шаг 45°.', 'r — расстояние от оси до вершины, ±0,1 мм.', 'φ — угол от биссектрисы первого зуба, ±0,5°.', 'Вершины соединять прямыми по порядку.', 'Положительный обход — против часовой стрелки', 'при наблюдении с торца +Z (сечения Б-Б и В-В).']):s.text(540,354+j*8,t,3.5,False)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();t,g,a,b,c=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0305 Втулка двухпрофильная');s.rect(20,5,836,589,.6)
    cut(s,a,A,mut);projection(s,t,T);projection(s,t if mut=='wrong_bottom' else g,G)
    # Removed transverse sections: nested outer/inner loops form one connected annulus.
    def removed(q,fn):cut(s,{'section':q['section'],'full':{'sharp':q['section'],'silhouette':[]}},fn,mut)
    removed(b,B);removed(b if mut=='swap_cuts' else c,C)
    s.text(180,45,'А-А',7);scaled_heading(s,425,24,'Б-Б','(3:1)' if mut=='wrong_scale_label' else '(2,5:1)');scaled_heading(s,680,24,'В-В','(2,5:1)');s.text(390,271,'Г',7)
    draw_center(s,(180,80),(180,139),anchors=[]);draw_center(s,(180,161),(180,205),anchors=[])
    for fn,cx,cy,rad,fr in [(T,180,365,88,78),(G,390,365,88,78),(B,425,145,110,97.5),(C,680,145,110,97.5)]:
        draw_center(s,(cx-rad-5,cy),(cx+fr,cy),anchors=[(cx,cy)]);draw_center(s,(cx,cy-rad-5),(cx,cy+rad+(0 if fn==T else 5)),anchors=[(cx,cy)])
    for x in (74,285):section_mark(s,(x,365),(1,0),(0,1) if mut=='wrong_cut' else (0,-1),'А')
    for y,lab in ((180,'Б'),(114,'В')):
        for x in (35,282):section_mark(s,(x,y),(1,0),(0,1),lab)
    s.line((180,224),(180,207),.22);s.arrow(180,207,0,-1);s.text(180,235,'Г',7)
    s.vd(55,88,200,92,92,'56±0,1');s.vd(70,140,200,128,92,'30±0,1');s.vd(80,160,200,128,92,'20±0,1')
    s.line((128,158),(232,158),.22);s.arrow(128,158,-1,0);s.arrow(232,158,1,0);s.dtext(180,156.4,'Ø52±0,1')
    s.vd(60,277,453,180,180,'Ø88±0,1');s.line((180,453),(180,467),.22);s.line((180,465),(258,465),.22);s.arrow(180,465,-1,0);s.arrow(258,465,1,0);s.dtext(219,463.4,'39±0,1');s.hd(92,258,480,365,365+2*math.sqrt(44**2-39**2),'83*')
    phase(s,B,8 if mut=='wrong_phase_geometry' else 5,'22°±0,5°' if mut=='swap_phase_text' else '5°±0,5°',(548,126),mut)
    phase(s,C,22,'5°±0,5°' if mut=='swap_phase_text' else '22°±0,5°',(807,101),mut)
    # Four explicit roughness surface assignments; no method inferred.
    rough_shelf(s,(128,147),145,150.2,178,'left','Ra 1,25')
    rough_shelf(s,(258,95),270,68,301,'left','Ra 3,2')
    aa=profile(6,5,(-14,-7,7,14),(23,18,18,23));tip=B(add(aa[1],sub(aa[2],aa[1]),.5));rough_shelf(s,tip,429,123,456,'right','Ra 1,6' if mut=='swap_ra' else 'Ra 2,5')
    bb=profile(8,22,(-12,0,12),(24,17.5,24));tip2=C(add(bb[18],sub(bb[19],bb[18]),.5));rough_shelf(s,tip2,683,170,710,'right','Ra 2,5' if mut=='swap_ra' else 'Ra 1,6')
    table(s,mut)
    notes=['1. А — пояс от нижнего торца до z=20;', '    Б — от z=30 до верхнего торца.', '2. +X от общей оси в сторону лыски;', '    фазы заданы на Б-Б и В-В.', '3. Ra 2,5 — все грани А; Ra 1,6 — все грани Б.', '4. Авторские полигональные профили;', '    нормативное зацепление не установлено.', '5. Для выпуска пересмотреть размерную схему.', '6. 83* — размер для справок.', '7. Материал, технология не заданы.', '8. Учебный лист. Не для производства.']
    for j,k in enumerate(notes):s.text(654,445+j*8,k,3.5,False)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation='СПУРВ.0305',name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0305.step',ROOT/'SPURV-0305.pdf')
