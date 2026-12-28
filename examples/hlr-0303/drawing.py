from terminal_tick import draw_tick
import math,csv
from geometry import ROOT,views,read_occurrences,closed_loops
import json
R=json.loads((ROOT/"requirements.json").read_text())
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(55+2*q[0],130-2*q[1]);T=lambda q:(55+2*q[0],390-2*q[1]);A=lambda q:(395+2*q[0],145-2*q[1]);B=lambda q:(420+2*q[0],315-2*q[1])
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
  base=n=='P3_BASE';uncut=z.get('uncut_longitudinal')
  if uncut and m!='hatch_uncut':continue
  if m=='base_unhatched_'+tag and base:continue
  if m=='guide_unhatched_'+tag and not base:continue
  hatch(s,z,fn,1 if base else -1,4 if base else 5)
 if m=='section_only_'+tag:
  for n,z in sec.items():
   for row in z['section']:
    for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.60)
 else:outline(s,g,fn)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def mark(s,x,y,t,d,m,tag):
 if m=='missing_'+tag:return
 dx,dy=d
 if m=='reverse_'+tag:dx,dy=-dx,-dy
 draw_tick(s,(x,y),((-1 if x==45 else 1),0) if tag=='A' else (0,(-1 if y==218 else 1)),5,m,first=(tag=='A' and x==45),width=.8,first_vector=(-dy,dx));s.line((x-13*dx,y-13*dy),(x,y),.30);bigarrow(s,x,y,dx,dy)
 if tag=='A':s.text(x, y+18,t,7)
 else:s.text(x-20*dx,y+2,t,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.30);s.line(el,end,.30);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
 s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 a,d,gr=read_occurrences(step);f,t,ac,bc=views(a,d)
 outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,B,m,'B');s.text(535,40,'А-А',7);s.text(500,210,'Б-Б',7)
 s.hd(55,335,415,390,390,'140*' if m!='wrong_length' else '141*');s.vd(35,230,390,55,55,'80*');s.vd(355,38,130,255,335,'46*' if m!='wrong_height' else '45*')
 # Centre addresses on top: actual visible head or mounting-hole centre, not nominal inferred threads.
 for x,y,r in [(32,25,10),(100,55,13),(20,25,3),(44,25,3),(85,55,4),(115,55,4),(10,70,4),(130,10,4)]:
  X,Y=T((x,y));rp=2*r;s.center((X-rp-3,Y),(X+rp+3,Y),anchors=[(X,Y)],solid=r<=4);s.center((X,Y-rp-3),(X,Y+rp+3),anchors=[(X,Y)],solid=r<=4)
 # Main assembly axes in projected longitudinal views, no fabricated thread flanks.
 for x,hi in ((32,43),(100,46)):
  s.center(F((x,-2)),F((x,hi+3)),anchors=[])
 s.center(A((32,-2)),A((32,46)),anchors=[]);s.center(B((55,-2)),B((55,49)),anchors=[])
 # Section cuts through actual group axes and observer directions.
 for xx in (45,348):mark(s,xx,340,'А',(0,-1),m,'A')
 for yy in (218,402):mark(s,255,yy,'Б',(-1,0),m,'B')
 # Parent assembly positions only; children have separate local numbering in their own specifications.
 pos(s,A((36,41)),(485,48),(515,48),2 if m=='wrong_pos1' else 1)
 pos(s,B((65,28)),(565,235),(590,235),1 if m=='wrong_pos2' else 2)
 pos(s,F((75,7)),(230,150),(260,150),3)
 # Actual overall section height for plate. Main plate thickness reference.
 s.vd(690,117,145,675,675,'14*')
 # Controlled nominal axis table: physical addresses from root lower-front-left and own actual part bores.
 x=[380,421,459,497,548,635];y0=365;dy=11
 s.text(x[0],355,'Координаты осей отверстий плиты, мм*',5,False)
 rows=[('Адрес','X','Y','⌀','Назначение'),('А1','32','25','12','Ось узла поз.1'),('А2','20','25','4','Крепёж поз.1'),('А3','44','25','4','Крепёж поз.1'),('Б1','100','55','16','Ось узла поз.2'),('Б2','85','55','5','Крепёж поз.2'),('Б3','115','55','5','Крепёж поз.2'),('В1','10','70','8','Установочное'),('В2','130','10','8','Установочное')]
 if m=='swap_axes':rows[2],rows[3]=rows[3],rows[2]
 if m=='wrong_bore':rows[4]=('Б1','100','55','15','Ось узла поз.2')
 for i in range(len(rows)+1):s.line((x[0],y0+dy*i),(x[-1],y0+dy*i),.30)
 for xx in x:s.line((xx,y0),(xx,y0+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(380,478,'Начало: левый передний нижний угол плиты.',3.5,False);s.text(380,488,'X вдоль длины, Y вдоль ширины, Z вверх.',3.5,False)
 # Explicit addressed top labels alongside visible centres; do not obstruct centre crosses.
 for xx,yy,tx in [(32,4,'А1'),(14,35,'А2'),(50,35,'А3'),(100,72,'Б1'),(75,45,'Б2'),(124,45,'Б3'),(10,61,'В1'),(130,20,'В2')]:s.text(*T((xx,yy)),tx,3.5)
 notes=['1. * Размеры для справок.','2. Поз. 1 и 2 — самостоятельные подузлы;','   состав каждого в своей спецификации.','3. Пальцы и фиксаторы показаны без резьбы;','   продольно не рассечены.','4. Рабочие сопряжения, подвижность, нагрузка','   и способ крепления не утверждены.','5. Материал, точность, деталировка не заданы.','6. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[6]='   и способ крепления подтверждены.'
 for i,tx in enumerate(notes):s.text(652,444+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,which='root',m=None):
 info=R if which=='root' else R['subassemblies'][which]
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(info['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
 if which=='root':
  heading(33.6,'Документация');s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
  heading(57.6,'Сборочные единицы');heading(89.6,'Детали');part=R['root_parts'];ys=[65.6,73.6,97.6]
 else:heading(33.6,'Детали');part=info['parts'];ys=[41.6,49.6,57.6,65.6]
 for row,y in zip(part,ys):
  if m=='missing_row' and row['position']==2:continue
  s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'] if m!='wrong_child_designation' or row['position']!=2 else 'СПУРВ.0303.999',3.3,False);s.text(112,y,row['name'],3.3,False)
  s.text(178,y,str(row['quantity']+(1 if m=='wrong_quantity' and row['position']==2 else 0)),3.4);s.text(184,y,'СБ не вып.' if which=='root' and row['position']<3 else 'Не выпущ.',2.4,False)
 if m=='flatten_children':s.text(112,113.6,'Палец круглый',3.3,False);s.text(36,113.6,'4',3.4);s.text(42,113.6,'СПУРВ.0303.102',3.3,False);s.text(178,113.6,'1',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,info['designation'],info['name'],m)
 if m=='spec_field26':s.rect(20,5,90,19,.48)
 s.c.showPage();s.c.save()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in R['root_parts'])
def child_csv(path,which):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['subassemblies'][which]['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз. родителя','Локальная поз.','Вхождение XCAF','Обозначение','Тип'))
  for p in R['root_parts']:
   w.writerow(['',p['position'],p['occurrence'],p['designation'],'узел' if p['position']<3 else 'деталь'])
   if p['position']<3:
    h=R['subassemblies']['A' if p['position']==1 else 'B']
    for q in h['parts']:
     for n in q['occurrences']:w.writerow([p['position'],q['position'],p['occurrence']+'/'+n,q['designation'],'деталь'])
if __name__=='__main__':
 render(ROOT/'SPURV-0303.step',ROOT/'SPURV-0303.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
 for x in ('A','B'):specification(ROOT/('specification-'+x+'.pdf'),x);child_csv(ROOT/('specification-'+x+'.csv'),x)
