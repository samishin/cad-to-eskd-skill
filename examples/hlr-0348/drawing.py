from terminal_tick import draw_tick
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,validate_authority
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(45+2*q[0],130-2*q[1]);T=lambda q:(45+2*q[0],330-2*q[1]);A=lambda q:(440+2*q[0],130-2*q[1]);K=lambda q:(440+2*q[0],250-2*q[1]);B=lambda q:(440+2*q[0],435-2*q[1]);
MAPS=(F,T,A,K,B)
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def hatch(s,g,fn,direction,spacing):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for z in p[1:]:path.lineTo(*s.p(*z))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if direction>0:
  for k in range(0,1450,spacing):s.line((k,0),(k-594,594),s.thin)
 else:
  for k in range(-594,842,spacing):s.line((k,0),(k+594,594),s.thin)
 s.c.restoreState()
def draw_cut(s,cut,fn,m,tag):
 g,sec=cut
 for n,z in sec.items():
  if n=='O3_PIN' and m!='pin_hatched':continue # solid pin in longitudinal assembly cut
  if m=='base_unhatched_'+tag and n=='O1_BASE':continue
  hatch(s,z,fn,1 if n=='O1_BASE' else -1,4 if n=='O1_BASE' else 5)
 if m=='section_only_'+tag:
  for n,z in sec.items():
   for row in z['section']:
    for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.60)
 else:outline(s,g,fn)
def bigarrow(s,x,y,dx,dy):
 a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def mark(s,x,y,t,m,tag):
 if m=='missing_'+tag:return
 dx,dy=0,-1
 if m=='reverse_'+tag:dy=1
 draw_tick(s,(x,y),((-1 if x==35 else 1),0),5,m,first=(tag=='A' and x==35),width=.8,first_vector=(-1,0));s.line((x,y-13*dy),(x,y),.30);bigarrow(s,x,y,dx,dy);s.text(x,y+21,t,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.30);s.line(el,end,.30);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def render(step,alternate,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 a,d=read_occurrences(step);b,e=read_occurrences(alternate);f,t,ac,kc,bb=views(a,d,b,e)
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,kc,K,m,'K');outline(s,t if m=='alternate_actual_A' else bb,B)
 if m=='both_B_main':outline(s,bb,T)
 s.text(602,35,'А-А',7);s.text(602,155,'Б-Б',7)
 s.text(602,285,'Положение Б. Те же поз. 2, 3' if m!='wrong_alternate_caption' else 'Новый упор и палец',5)
 s.text(205,35,'Положение А',5)
 s.center((540,73),(540,136),anchors=[(540,86)]);s.center((680,105),(680,136),anchors=[(680,120)])
 s.hd(45,365,350,330,330,'160*' if m!='wrong_length' else '161*');s.vd(390,190,330,365,365,'70*');s.vd(390,46,130,177,365,'42*')
 # Actual station correspondence measured between two bore axes in actual plan.
 for x in (50,120):
  for fn in (T,B):
   X,Y=fn((x,43));s.center((X-17,Y),(X+17,Y),anchors=[(X,Y)]);s.center((X,Y-17),(X,Y+17),anchors=[(X,Y)])
 s.hd(145,285,180,244,244,'70*' if m!='wrong_spacing' else '71*')
 for x in (35,375):mark(s,x,244,'А',m,'A');mark(s,x,272,'Б',m,'K')
 pos(s,F((75,5)),(245,150),(270,150),1);pos(s,F((64,34)),(205,62),(230,62),2 if m!='wrong_pos' else 3);pos(s,F((50,23.5)),(110,72),(85,72),3)
 # Alternate same identity, position numbers do not add records.
 pos(s,B((136-3,35)),(783,341),(809,341),2);pos(s,B((120,43)),(783,306),(809,306),3)
 x=(45,97,145,193,241,289,337);y0=400;dy=11
 rows=[('Положение','X упора','Y упора','X пальца','Y пальца','X торца'),('А','24','18','50','43','66'),('Б','94','18','120','43','136')]
 if m=='wrong_B_table':rows[2]=('Б','93','18','120','43','136')
 s.text(45,390,'Координаты от нижнего левого угла плиты, мм*',3.5,False)
 for i in range(len(rows)+1):s.line((x[0],y0+dy*i),(x[-1],y0+dy*i),.30)
 for xx in x:s.line((xx,y0),(xx,y0+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(45,450,'X — вдоль длины, Y — вдоль ширины.',3.5,False);s.text(45,460,'Опора поз. 1 одинакова в двух положениях.',3.5,False)
 notes=['1. * Размеры для справок.','2. Положения А и Б — отдельные состояния','   перестановки одних и тех же поз. 2 и 3.','3. Состав изделия в спецификации один.','4. Траектория, посадки, удержание, нагрузки','   и технология не утверждены.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Два самостоятельных комплекта упора.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
NAMES=[('Плита с двумя','установочными местами'),('Упор с интегральным','установочным выступом'),('Палец со ступенью',)]
def specification(path,m=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20,28,36,44,52,60,76,92,108]+list(range(116,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
 heading(33.6,'Документация');s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False);heading(57.6,'Детали')
 for i,(r,y) in enumerate(zip(R['definitions'],(65.6,81.6,97.6))):
  if m=='missing_part' and i==1:continue
  s.text(36,y,str(i+1),3.4);s.text(42,y,r['designation'],3.3,False)
  for j,t in enumerate(NAMES[i]):s.text(112,y+8*j,t,3.3,False)
  s.text(178,y,'2' if m=='duplicate_B_qty' and i==1 else '1',3.4);s.text(184,y,'Не выпущ.',2.4,False)
 if m=='duplicate_B_row':s.text(36,113.6,'4',3.4);s.text(42,113.6,R['definitions'][1]['designation'],3.3,False);s.text(178,113.6,'1',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],m)
 if m=='field26':s.rect(20,5,90,19,.48)
 s.c.showPage();s.c.save()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']]for p in R['definitions'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Определение','Обозначение','Кол.'));w.writerows([p['position'],p['occurrences'][0],p['id'],p['designation'],1]for p in R['definitions'])
if __name__=='__main__':
 render(ROOT/'SPURV-0348.step',ROOT/'alternate-B.step',ROOT/'SPURV-0348.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
