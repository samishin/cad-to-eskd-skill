"""One nominal civil assembly sheet and separate first-page A4 specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S as BaseS,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
class S(BaseS):
    def line(self,a,b,width=.24):super().line(a,b,max(.30 if self.w>840 else .20,width))
    def poly(self,pts,width=.42,fill=0):super().poly(pts,max(.30 if self.w>840 else .20,width),fill)
    def circle(self,x,y,r,w=.6,dash=None):super().circle(x,y,r,max(.30 if self.w>840 else .20,w),dash=dash)
    def arc(self,x,y,r,start,extent,w=.23):super().arc(x,y,r,start,extent,max(.30 if self.w>840 else .20,w))
def F(p):return (160+2*p[0],190-2*p[1])
def T(p):return (160+2*p[0],350-2*p[1])
def A(p):return (420+2*p[0],190-2*p[1])
def B(p):return (680+2*p[0],190-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,direction,spacing=4):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if direction>0:
        for k in range(0,1450,spacing):s.line((k,0),(k-594,594),.30)
    else:
        for k in range(-594,842,spacing):s.line((k,0),(k+594,594),.30)
    s.c.restoreState()
def draw_cut(s,cut,fn,mut,longitudinal):
    g,sec=cut
    for n,z in sec.items():
        p=int(n[1])
        if p==longitudinal and mut!='hatched_long_pin':continue
        if p==1 and mut=='base_unhatched':continue
        if p in (6,7) and mut=='spacer_unhatched':continue
        direction=1 if p in (1,3,6,7) else -1
        hatching(s,z,fn,direction,5 if p in (6,7) else 4)
    outline(s,g,fn)
def mark(s,x,y,t,d):
    dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-12*dx,y-12*dy),(x,y),.30)
    a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1)
    s.text(x-18*dx,y-18*dy,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.30);s.line(elbow,end,.30)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
LEADS=[('P1_BASE','A',(-40,4),(315,210),(294,210),1),
       ('P2_LINK','A',(-15,30),(365,100),(345,100),2),
       ('P3_HEAD','B',(0,56),(740,45),(762,45),3),
       ('P4_PIN_X','A',(-6,24),(480,225),(505,225),4),
       ('P5_PIN_Y','B',(0,44),(770,108),(790,108),5),
       ('P6_SPACER_X_R','A',(22,30),(500,100),(525,100),6),
       ('P7_SPACER_Y_B','B',(15,49),(748,72),(770,72),7)]
def render(step,pdf,mut=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
    a,d=read_occurrences(step);f,t,ac,bc=views(a,d)
    s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T)
    draw_cut(s,ac,A,mut,4);draw_cut(s,bc,B,mut,5)
    s.text(420,36,'А-А',7);s.text(680,36,'Б-Б',7)
    s.hd(70,250,212,190,190,'90*' if mut!='wrong_length' else '91*')
    s.vd(45,70,190,178,70,'60*')
    s.vd(45,280,420,70,70,'70*')
    s.vd(316,142,190,352,330,'24*' if mut!='wrong_x_height' else '25*')
    s.vd(590,102,190,628,610,'44*' if mut!='wrong_y_height' else '45*')
    draw_center(s,(345,142),(495,142),anchors=[A((0,24))],width=.30)
    draw_center(s,(620,102),(740,102),anchors=[B((0,44))],width=.30)
    draw_center(s,(410,102),(430,102),anchors=[A((0,44))],width=.30)
    draw_center(s,(420,90),(420,114),anchors=[A((0,44))],width=.30)
    draw_center(s,(666,142),(694,142),anchors=[B((0,24))],width=.30)
    draw_center(s,(680,128),(680,156),anchors=[B((0,24))],width=.30)
    # Plan section traces identify the actual two perpendicular axes.
    for xx in (62,258):mark(s,xx,350,'А',(0,1) if mut=='reverse_A' else (0,-1))
    for yy in (272,428):mark(s,160,yy,'Б',(-1,0) if mut!='reverse_B' else (1,0))
    for n,v,xy,el,end,k in LEADS:
        if mut=='missing_position' and k==7:continue
        pt=(A if v=='A' else B)(xy)
        if mut=='wrong_spacer_tip' and k==6:pt=A((28,30))
        pos(s,pt,el,end,5 if mut=='wrong_position' and k==6 else k)
    # Reference axes, no asserted operational fit/clearance.
    notes=['1. * Размеры для справок.','2. Оси X и Y взаимно перпендикулярны.','    Поз. 4: палец X; поз. 5: палец Y.','3. Способ удержания пальцев не задан.','4. Материал, посадки и технология не утверждены.','5. Деталировки не входят в комплект.','6. Учебная сборка. Не для производства.']
    if mut=='wrong_note':notes[1]='2. Оси X и Y параллельны.'
    for i,txt in enumerate(notes):s.text(646,446+10*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True,blank_organization=True)
    s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.6),(112+w,y+1.6),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'].replace(' СБ','СБ'),3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали' if mutation!='wrong_section' else 'Стандартные изделия')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        if mutation=='false_BCH' and i==0:s.text(23,y,'БЧ',2.5)
        s.text(36,y,str(row['position'] if mutation!='wrong_position' or i!=2 else 4),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
        s.text(178,y,str(1 if mutation=='wrong_quantity' and row['position']==6 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],R['name'],mutation);s.finish()
def spec_csv(path,mutation=None):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],'Детали',p['designation'],p['name'],1 if mutation=='wrong_quantity' and p['position']==6 else p['quantity']] for p in R['parts'])
def occurrences_csv(path,mutation=None):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'))
        w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'] if not(mutation=='missing' and n=='P7_SPACER_Y_B'))
if __name__=='__main__':
    render(ROOT/'SPURV-0267.step',ROOT/'SPURV-0267.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
