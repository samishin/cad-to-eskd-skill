"""One A1 assembly, two authorized static states, separate A4 spec and actual state BOMs."""
import math,csv,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from assembly_intake import read_inventory
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(100+2*p[0],130-2*p[1])
T=lambda p:(100+2*p[0],320-2*p[1])
A=lambda p:(440+2*p[0],145-2*p[1])
B=lambda p:(440+2*p[0],315-2*p[1])
MAP=dict(F=F,T=T,A=A,B=B)
@lru_cache(maxsize=3)
def actual(path,ph):
 a,d=read_occurrences(path);return views(a,d)
def segments(data,keys):
 seen=set()
 for k in keys:
  for row in data[k]:
   for a,b in zip(row,row[1:]):
    key=tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
    if key not in seen and math.dist(a,b)>1e-8:seen.add(key);yield a,b
def outline(s,g,fn,keys=('sharp','silhouette')):
 for a,b in segments(g,keys):s.line(fn(a),fn(b),.60)
def hatch(s,g,fn,sg):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 H=s.h;W=s.w
 for k in (range(0,int(W+H)+10,4) if sg>0 else range(-int(H),int(W)+10,5)):s.line((k,0),(k+(-H if sg>0 else H),H),.3)
 s.c.restoreState()
def add(p,d,L):return(p[0]+L*d[0],p[1]+L*d[1])
MARKS=[]
for y,lab in [(20,'А'),(45,'Б')]:
 for x,o in [(100,(-1,0)),(300,(1,0))]:
  tip=add(T((0,y)),(0,0),0);tip=add((x,tip[1]),o,2.5);d=(0,-1);anchor=add(add(tip,d,-16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8);s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.3);s.line(el,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
POS=[(T((10,12)),(76,338),(60,338),1),(T((85,50)),(327,175),(350,175),2)]
NOTES=['1. * Размеры для справок.','2. Детальные листы .001 и .002 — учебные.','3. Контакт номинальный, плоский;','    крепление и способ соединения не заданы.','4. Материал, масса, допуски,','    шероховатость и технология не заданы.','5. Учебная КД. Не для производства.']
CROSSES=[(T((20,20)),12,False)]
AXES=[((480,99),(480,120),()),((618,295),(644,295),())]
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=view_data or actual(str(Path(step).resolve()),sha(step))
 for k in ('F','T'):outline(s,gs[k],MAP[k])
 for k in ('A','B'):
  g,sec=gs['A' if mut=='wrong_B_plane' and k=='B' else k];fn=MAP[k]
  for n,z in sec.items():
   if n=='RIGHT' and mut=='missing_hatch':continue
   hatch(s,z,fn,1 if n=='LEFT' or mut=='same_hatch' else -1)
  if mut=='section_only' and k=='B':
   for z in sec.values():outline(s,z,fn,('section',))
  else:outline(s,g,fn)
 for x,y,tx in [(540,84,'А–А'),(540,244,'Б–Б')]:s.text(x,y,tx if mut!='wrong_label' or tx!='Б–Б' else 'А–А',7)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for a,b,c,n in POS:
  if n==1 and mut=='old_position1':a,b,c=T((10,34)),(76,242),(60,242)
  pos(s,a,b,c,1 if mut=='wrong_position' and n==2 else n)
 s.hd(100,300,50,90,90,'100*' if mut!='wrong_length' else '101*');s.vd(75,90,130,100,100,'20*')
 s.hd(100,195,70,90,90,'47,5*');s.hd(100,185,151,130,130,'42,5*');s.vd(375,200,320,300,300,'60*')
 from centerlines import draw_center
 if mut!='missing_axes':
  for (x,y),r,small in CROSSES:
   draw_center(s,(x-r,y),(x+r,y),anchors=((x,y),),solid=small,width=.3)
   draw_center(s,(x,y-r),(x,y+r),anchors=((x,y),),solid=small,width=.3)
  for a,b,anchors in AXES:draw_center(s,a,b,anchors=anchors,width=.3)
 s.text(100,370,'Начало X, Y, Z — левый передний нижний угол.',3.5,False)
 s.text(100,380,'Обе детали имеют единичное положение в сборке.',3.5,False)
 s.text(100,390,'А–А: Y=20; Б–Б: Y=45.',3.5,False)
 s.text(100,400,'Номинальный стык — плоскость через всю толщину.',3.5,False)
 for i,tx in enumerate(NOTES):s.text(652,480+7*i,tx if mut!='fake_release' or i!=5 else '    Допускается нагрузка 100 Н.',3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' — Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
 heading(33.6,'Документация')
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0376 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,k in enumerate(('P1','P2')):
  row=R['definitions'][k];y=65.6+8*i
  s.text(23,y,'А3' if mut=='wrong_detail_format' and i==1 else 'А2',2.7)
  s.text(36,y,str(i+1),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and i==1 else 1),3.4)
  s.text(184,y,'Учебн.' if mut!='fake_release' else 'Выпущен',2.4,False)
 if mut=='fake_fastener':s.text(36,97.6,'4',3.4);s.text(112,97.6,'Болт',3.3,False);s.text(178,97.6,'2',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([i,'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],1] for i,k in enumerate(('P1','P2'),1))
def occurrences_csv(path,step=ROOT/'SPURV-0387.step'):
 inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','X, мм','Y, мм','Z, мм'))
  for i,(k,n) in enumerate((('P1','LEFT'),('P2','RIGHT')),1):
   q=leaves[n];xyz=[q['world_matrix_mm'][j][3] for j in range(3)]
   w.writerow([i,n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],*[format(v,'.9g') for v in xyz]])

if __name__=='__main__':
 render(ROOT/'SPURV-0387.step',ROOT/'SPURV-0387.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
