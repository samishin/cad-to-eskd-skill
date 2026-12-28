from geometry import ROOT,R,views,read_occurrences,closed_loops,L,Q
import math,csv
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
def F(p):return (160+2*p[0],145-2*p[1])
def T(p):return (160+2*p[0],350-2*p[1])
def A(p):return (430+2*p[0],145-2*p[1])
def B(p):return (690+2*p[0],145-2*p[1])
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
def mark(s,x,y,t,d):
    dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-12*dx,y-12*dy),(x,y),.30)
    a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1)
    s.text(x-18*dx,y-18*dy,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.30);s.line(elbow,end,.30)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def draw_cut(s,cut,fn,mut):
    g,sec=cut
    for n,z in sec.items():
        p=int(n[1])
        if p==1 and mut=='base_unhatched':continue
        if p==8 and mut=='ring_unhatched':continue
        direction,space={1:(1,5),2:(1,3),3:(-1,3),4:(1,4),5:(1,3),6:(-1,3),7:(1,4),8:(-1,5)}[p]
        hatching(s,z,fn,direction,space)
    if mut=='removed_sections':
        for z in sec.values():
            for row in z['section']:
                for a,b in zip(row,row[1:]):
                    if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
    else:outline(s,g,fn)
LEADS=[('P1_BASE','A',(-50,5),(328,176),(350,176),1),
       ('P2_PAD_L','A',(-45,12.5),(320,101),(300,101),2),
       ('P3_SLEEVE_L','A',(-44,17),(354,61),(376,61),3),
       ('P4_INSERT_L','A',(-22,29),(410,62),(432,62),4),
       ('P5_PAD_R','B',(-43,14),(584,105),(563,105),5),
       ('P6_TUBE_R','B',(-20.8,34),(680,51),(702,51),6),
       ('P7_RING_LOW','B',(-40,19),(588,80),(566,80),7),
       ('P8_RING_UP','B',(-17,24),(681,93),(702,93),8)]
def render(step,pdf,mut=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
    a,d=read_occurrences(step);f,t,ac,bc=views(a,d)
    s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,mut);draw_cut(s,bc,B,mut)
    s.text(430,30,'А-А',7);s.text(690,30,'Б-Б',7)
    s.hd(40,280,167,145,145,'120*' if mut!='wrong_length' else '121*')
    s.vd(293,65,145,234,280,'40*')
    s.vd(29,270,430,40,40,'80*')
    for x,y,r in ((-29,-10,18),(28,12,15)):
        cx,cy=T((x,y));ext=2*r+4;draw_center(s,(cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)],width=.30);draw_center(s,(cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)],width=.30)
    # Independent plan coordinates from actual axes, assembly reference only.
    s.hd(40,102,448,430,410,'31*')
    s.hd(102,216,448,410,360,'57*' if mut!='wrong_spacing' else '56*')
    s.vd(294,326,370,250,142,'22*' if mut!='wrong_y_spacing' else '21*')
    s.vd(294,370,430,142,280,'30*')
    # Distinct actual A and B stations, opposite observer directions to show actual group geometry.
    for xx in (32,288):
        mark(s,xx,370 if mut!='wrong_cut_A_station' else 372,'А',(0,1) if mut=='reverse_A' else (0,-1))
        mark(s,xx,326 if mut!='wrong_cut_B_station' else 324,'Б',(0,-1) if mut=='reverse_B' else (0,1))
    for n,v,xy,el,end,k in LEADS:
        if mut=='missing_position' and k==8:continue
        pt=(A if v=='A' else B)(xy)
        if mut=='wrong_ring_tip' and k==8:pt=B((-40,19))
        pos(s,pt,el,end,7 if mut=='wrong_position' and k==8 else k)
    # Overall package reference dimensions; no fictitious fit or part dimensions issuing detail KD.
    table=[('Параметр*','Левая группа','Правая группа'),('X оси от левого края, мм','31','88'),('Y оси от переднего края, мм','30','52'),
       ('Высота верхней плоскости местной плиты, мм','15','17'),('Высота втулки от низа основания, мм','33','40'),
       ('Диаметр нижней номинальной поверхности втулки, мм','24','18'),('Минимальный диаметр прохода, мм','10','9'),
       ('Высота ступени вложенной втулки, мм','23','—'),('Высота кольца поз. 7 / поз. 8, мм','—','4 / 6'),('Наружный диаметр колец поз. 7 / поз. 8, мм','—','30 / 26')]
    if mut=='wrong_table':table[8]=('Высота кольца поз. 7 / поз. 8, мм','—','6 / 4')
    if mut=='false_fit_table':table[5]=('Диаметр нижней номинальной поверхности втулки, мм','24H7','18H7')
    cols=[380,655,733,815];y=229
    s.text(598,y-6,'Справочные размеры и адреса групп',4)
    for x in cols:s.line((x,y),(x,y+10*len(table)),.30)
    for i in range(len(table)+1):s.line((cols[0],y+i*10),(cols[-1],y+i*10),.30)
    for i,row in enumerate(table):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+7+10*i,q,3.5)
    notes=['1. * Размеры для справок.','2. Поз. 2-4 — левая группа, поз. 5-8 — правая.','3. Поз. 7 и 8 — два самостоятельных кольца.','4. Материал, посадки, способ крепления, нагрузки,','    допуски и технология не заданы.','5. Деталировки не входят в комплект.','6. Учебная сборка. Не для производства.']
    if mut=='false_authority':notes[4]='    Посадки и технология утверждены.'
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
        s.text(178,y,str(2 if mutation=='wrong_quantity' and row['position']==6 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],R['name'],mutation);s.finish()
def spec_csv(path,mutation=None):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],'Детали',p['designation'],p['name'],2 if mutation=='wrong_quantity' and p['position']==6 else p['quantity']] for p in R['parts'])
def occurrences_csv(path,mutation=None):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'))
        w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'] if not(mutation=='missing' and n=='P8_RING_UP'))
if __name__=='__main__':
    render(ROOT/'SPURV-0322.step',ROOT/'SPURV-0322.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
