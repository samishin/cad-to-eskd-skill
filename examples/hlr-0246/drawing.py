"""One A1 assembly sheet + separate A4 first specification, nominal fixture."""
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
def F(p):return (160+2*p[0],135-2*p[1])
def T(p):return (160+2*p[0],340-2*p[1])
def A(p):return (605+4*p[0],175-4*p[1])
def B(p):return (605+4*p[0],390-4*p[1])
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
def draw_cut(s,cut,fn,mutation):
    g,sec=cut
    for n,z in sec.items():
        p=int(n[1])
        if p==5 and mutation!='hatched_pin':continue
        if p==4 and mutation!='hatched_key':continue
        if p==1 and mutation=='base_unhatched':continue
        if p==3 and mutation=='ring_unhatched':continue
        direction=1 if p in (1,3,4,5) else -1
        if p==2 and mutation=='same_hatch':direction=1
        hatching(s,z,fn,direction,6 if p==3 else 4)
    if mutation=='section_only':
        for z in sec.values():
            for row in z['section']:
                for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g,fn)
def mark(s,x,y,t,d):
    dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-9*dx,y-9*dy),(x,y),.30);s.arrow(x,y,dx,dy)
    if dx:s.text(x-14*dx,y-3,t,7)
    else:s.text(x-4,y-15*dy,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.30);s.line(elbow,end,.30)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
LEADS=[('P1_BASE','A',(-40,9),(390,180),(370,180),1),
       ('P2_COVER','A',(-42,23),(390,70),(370,70),2),
       ('P3_RING','A',(-25,17),(505,24),(480,24),3),
       ('P4_KEY','B',(39,18),(810,245),(830,245),4),
       ('P5_PIN_A','A',(38,28),(790,33),(815,33),5)]
def cross(s,c,r,solid=False):
    draw_center(s,(c[0]-r-4,c[1]),(c[0]+r+4,c[1]),anchors=[c],solid=solid,width=.30)
    draw_center(s,(c[0],c[1]-r-4),(c[0],c[1]+r+4),anchors=[c],solid=solid,width=.30)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
    a,d=read_occurrences(step);f,t,ac,bc=views(a,d)
    s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T)
    draw_cut(s,ac,A,mutation);draw_cut(s,bc,B,mutation)
    s.text(605,29,'А–А',7);s.text(622,29,'(4:1)',3.5,False)
    s.text(605,238,'Б–Б',7);s.text(622,238,'(4:1)',3.5,False)
    # Nominal overall envelope, not working tolerances.
    s.hd(60,260,158,135,135,'⌀100*' if mutation!='wrong_gabarit' else '⌀101*')
    s.vd(38,75,135,236,60,'30*')
    # Pitch circle is reference geometry, not an actual machined contour.
    s.circle(160,340,76,.30,dash=(8,2,1,2))
    draw_center(s,(50,340),(270,340),anchors=[T((0,0))],width=.30);draw_center(s,(160,230),(160,450),anchors=[T((0,0))],width=.30)
    for x,y in R['pin']['centres']:cross(s,T((x,y)),10,solid=True)
    for radius,theta,label,distance in ((48,140,'⌀96*',14),(16,220,'⌀32*',22),(38,45,'⌀76*',35)):
        q=math.radians(theta);pt=T((radius*math.cos(q),radius*math.sin(q)))
        u=(math.cos(q),-math.sin(q));el=(pt[0]+distance*u[0],pt[1]+distance*u[1]);end=(el[0]+(-28 if u[0]<0 else 28),el[1])
        s.leader(pt,el,end,label if not(mutation=='wrong_pitch' and radius==38) else '⌀78*')
    for xx in (45,275):mark(s,xx,340,'А',(0,1) if mutation=='reverse_cut' else (0,-1))
    for yy in (225,455):mark(s,160,yy,'Б',(-1,0) if mutation!='reverse_B' else (1,0))
    for n,view,xy,el,end,k in LEADS:
        if mutation=='missing_position' and k==4:continue
        pt=(A if view=='A' else B)(xy)
        if mutation=='wrong_ring_tip' and k==3:pt=A((-35,17))
        pos(s,pt,el,end,4 if mutation=='wrong_position' and k==3 else k)
    # Reference key position from disk axis, physical length on enlarged B.
    draw_center(s,(605,255),(605,405),anchors=[(605,390)],width=.30)
    draw_center(s,(761,298),(761,400),anchors=[(761,318)],width=.30)
    s.hd(605,761,414,400,400,'39*')
    # Pin axis in the true longitudinal view.
    draw_center(s,(757,49),(757,145),anchors=[(757,101)],width=.30)
    notes=['1. * Размеры для справок.',
           '2. Три оси пальцев по окружности ⌀76*, шаг 120°*.',
           '3. Поз. 3 и 4 — отдельные вставка и шпонка.',
           '4. Пальцы поз. 5 гладкие; способ удержания не задан.',
           '5. Материал, масса, посадки и технология не утверждены.',
           '6. Деталировки не входят в комплект.',
           '7. Учебная сборка. Не для производства.']
    if mutation=='wrong_note':notes[1]='2. Две оси пальцев по окружности ⌀76*, шаг 120°*.'
    for i,txt in enumerate(notes):s.text(646,446+10*i,txt,3.3,False)
    form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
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
        s.text(178,y,str(2 if mutation=='wrong_quantity' and row['position']==5 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],R['name'],mutation);s.finish()
def spec_csv(path,mutation=None):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],'Детали',p['designation'],p['name'],2 if mutation=='wrong_quantity' and p['position']==5 else p['quantity']] for p in R['parts'])
def occurrences_csv(path,mutation=None):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'))
        w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'] if not(mutation=='missing' and n=='P5_PIN_C'))
if __name__=='__main__':
    render(ROOT/'SPURV-0246.step',ROOT/'SPURV-0246.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
