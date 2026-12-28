import math,csv,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def F(p):return (80+2*p[0],110-2*p[1])
def T(p):return (80+2*p[0],320-2*p[1])
def A(p):return (80+2*p[0],450-2*p[1])
def B(p):return (520+2*p[0],310-2*p[1])
def C(p):return (420+2*p[0],450-2*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
 for line in g['sharp']+g['silhouette']:
  for aa,bb in zip(line,line[1:]):
   if math.dist(aa,bb)>1e-8:s.line(fn(aa),fn(bb),.6)
def hatching(s,g,fn,sg,offset=0):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if sg>0:
  for k in range(offset,1450,4):s.line((k,0),(k-594,594),.3)
 else:
  for k in range(-594+offset,842,4):s.line((k,0),(k+594,594),.3)
 s.c.restoreState()
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy)
 s.text(x-16*dx,y-16*dy+1,t,7)
def pos(s,anchor,elbow,end,n):
 s.line(anchor,elbow,.3);s.line(elbow,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name'])
 f,t,a,b,c=view_data or actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T)
 for data,fn in ((a,A),(b,B),(c,C)):
  g,sec,raw=data
  for n,z in sec.items():
   if mut=='missing_hatch' and n=='P2_X':continue
   hatching(s,z,fn,-1 if n=='P2_X' else 1,2 if n=='P3_Y' else 0)
  if mut=='hatched_pins':
   for n,z in raw.items():
    if n in ('P4_A','P5_B'):hatching(s,z,fn,1)
  outline(s,g,fn)
 s.text(190,395,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(600,255,'Б–Б',7);s.text(500,395,'В–В',7)
 for tip in ((65,242),(315,242)):mark(s,tip,(0,1 if mut=='reverse_A' else -1),'А')
 for tip in ((250,148),(250,332)):mark(s,tip,(-1,0),'Б')
 for tip in ((190,148),(190,332)):mark(s,tip,(-1,0),'В')
 s.hd(80,300,350,320,320,'110*' if mut!='wrong_gabarit' else '111*')
 s.vd(48,160,320,80,80,'80*')
 s.vd(320,70,110,210,300,'20*')
 for g in R['locators']:
  px,py=T(tuple(g['center_mm']));rr=g['diameter_mm']+3
  s.center((px-rr,py),(px+rr,py),anchors=[(px,py)])
  s.center((px,py-rr),(px,py+rr),anchors=[(px,py)])
 for xx,yy,n in ((190,450,20),(616,310,14),(498,450,20)):
  s.center((xx,yy-2*n-5),(xx,yy+7),anchors=[(xx,yy)])
 pos(s,F((15,4)),(57,65),(42,65),1)
 pos(s,F((20,11)),(95,65),(111,65),2)
 pos(s,F((55,17)),(220,48),(238,48),3)
 pos(s,A((55.75,16)),(246,389),(264,389),4 if mut!='wrong_position' else 5)
 pos(s,B((48.75,7)),(708,250),(726,250),5)
 table(s,(455,495,560,625,690,760,828),72,[('Поз.','X, мм','Y, мм','Слои','Диаметр*','Длина*'),('4','55','39','1–3','⌀6','20'),('5','85' if mut!='wrong_coordinate' else '86','48','1, 2','⌀8','14')],'Адреса интерфейсов',3.3)
 table(s,(455,498,558,618,678,828),131,[('Поз.','X*, мм','Y*, мм','Z*, мм','Габариты*'),('1','0','0','0','110×80×14'),('2','10' if mut!='wrong_plate_table' else '11','25','8','90×28×6'),('3','45','5','14','20×70×6')],'Габариты и расположение деталей',3.3)
 notes=['1. * Размеры для справок.', '2. X, Y от левого нижнего угла', '    основания; Z от его низа.', '3. Поз. 4 проходит через 1, 2, 3;', '    поз. 5 проходит через 1, 2.', '4. Пальцы авторские, посадки и', '    материал не утверждены.', '5. Деталировочные чертежи отсутствуют.', '6. Учебная сборка. Не для производства.']
 for i,q in enumerate(notes):s.text(652,445+8.5*i,q,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
    heading(33.6,'Документация')
    s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0324 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
        s.text(178,y,str(2 if mut=='wrong_quantity' and row['position']==5 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    if mut=='fake_pin_standard':s.text(36,113.6,'6',3.4);s.text(112,113.6,'ГОСТ 3128-70',3.3,False);s.text(178,113.6,'5',3.4)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0323.step',ROOT/'SPURV-0323.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
