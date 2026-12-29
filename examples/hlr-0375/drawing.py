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
F=lambda p:(85+2*p[0],140-2*p[1])
T=lambda p:(85+2*p[0],350-2*p[1])
A=lambda p:(440+2*p[0],185-2*p[1])
B=lambda p:(440+2*p[0],350-2*p[1])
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
MARKS=[((69,306),(0,-1),(-1,0),'А',(56,317)),((341,306),(0,-1),(1,0),'А',(354,317)),((269,174),(-1,0),(0,-1),'Б',(285,168)),((269,366),(-1,0),(0,1),'Б',(285,377))]
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8);s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.3);s.line(el,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
POS=[(F((10,4)),(59,112),(40,112),1),(F((30,28)),(130,61),(105,61),2),(F((90,29)),(340,90),(360,90),3)]
TCOLS=(85,145,205,265,325)
ROWS=[('Поз.','X, мм','Y, мм','Z, мм'),('1','0','0','0'),('2','18','14','13,5'),('3','90','58','18')]
NOTES=['1. * Размеры для справок.','2. Контакты только номинальные,','    геометрические; крепление не задано.','3. Отдельные чертежи деталей не выпущены.','4. Материал, масса, допуски,','    шероховатость и технология не заданы.','5. Учебная КД. Не для производства.']
CROSSES=[(T((8,72)),9,False),(T((112,8)),9,False),(T((92,57)),9,False),(T((90,58)),22,False),(A((24,22.5)),7.5,True),(F((24,22.5)),7.5,True)]
AXES=[((554,282),(554,319),())]
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=view_data or actual(str(Path(step).resolve()),sha(step))
 for k in ('F','T'):outline(s,gs[k],MAP[k])
 for k in ('A','B'):
  g,sec=gs['A' if mut=='wrong_B_plane' and k=='B' else k];fn=MAP[k]
  for n,z in sec.items():
   if n=='P2_STEPPED_PRISM' and mut=='missing_hatch':continue
   hatch(s,z,fn,1 if n=='P1_BASE' or mut=='same_hatch' else -1)
  if mut=='section_only' and k=='A':
   for z in sec.values():outline(s,z,fn,('section',))
  else:outline(s,g,fn)
 for k,x,y,tx in [('A',560,102,'А–А'),('B',520,267,'Б–Б')]:s.text(x,y,tx if mut!='wrong_label' or k!='B' else 'А–А',7)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for a,b,c,n in POS:
  if mut=='old_position3' and n==3:b,c=(309,58),(335,58)
  pos(s,a,b,c,1 if mut=='wrong_position' and n==2 else n)
 s.hd(85,325,158,140,140,'120*' if mut!='wrong_length' else '121*');s.vd(45,190,350,85,85,'80*');s.vd(365,72,140,159,325,'34*')
 from centerlines import draw_center
 if mut!='missing_axes':
  for (x,y),r,small in CROSSES:
   # P3 eccentric bore is the addressed cut feature; outer center is explicitly in placement table.
   if (x,y)==T((90,58)):continue
   draw_center(s,(x-r,y),(x+r,y),anchors=((x,y),),solid=small,width=.3);draw_center(s,(x,y-r),(x,y+r),anchors=((x,y),),solid=small,width=.3)
  for a,b,anchors in AXES:draw_center(s,a,b,anchors=anchors,width=.3)
 s.text(85,408,'Номинальные координаты начал деталей, мм',5,False)
 for x in TCOLS:s.line((x,418),(x,462),.3)
 for i in range(5):s.line((85,418+11*i),(325,418+11*i),.3)
 for i,row in enumerate(ROWS):
  for j,tx in enumerate(row):s.text((TCOLS[j]+TCOLS[j+1])/2,426+11*i,'15' if mut=='wrong_table' and (i,j)==(2,1) else tx,3.5)
 s.text(85,476,'От левого переднего нижнего угла основания.',3.5,False)
 s.text(85,486,'Разрезы: А–А при Y=22; Б–Б при X=92.',3.5,False)
 s.text(85,496,'Контакт поз. 1/2: Z=12+(X-12)/4; поз. 1/3: Z=14+(Y-46)/3.',3.5,False)
 s.text(85,506,'Ось отверстия поз. 3: X=92, Y=57; отверстие только в поз. 3.',3.5,False)
 for i,tx in enumerate(NOTES):s.text(652,476+7*i,tx if mut!='fake_release' or i!=4 else '4. Допускается нагрузка 100 Н.',3.5,False)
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
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0374 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,k in enumerate(('P1','P2','P3')):
  row=R['definitions'][k];y=65.6+8*i
  
  if mut=='wrong_detail_format' and i==2:s.text(23,y,'А2',2.7)
  s.text(36,y,str(i+1),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and i==2 else 1),3.4)
  s.text(184,y,'Не выпущ.' if mut!='fake_release' else 'Выпущен',2.4,False)
 if mut=='fake_fastener':s.text(36,97.6,'4',3.4);s.text(112,97.6,'Болт',3.3,False);s.text(178,97.6,'2',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([i,'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],1] for i,k in enumerate(('P1','P2','P3'),1))
def occurrences_csv(path,step=ROOT/'SPURV-0375.step'):
 inv=read_inventory(Path(step));leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','X, мм','Y, мм','Z, мм'))
  for i,(k,n) in enumerate((('P1','P1_BASE'),('P2','P2_STEPPED_PRISM'),('P3','P3_OBLIQUE_CYLINDER')),1):
   q=leaves[n];xyz=[q['world_matrix_mm'][j][3] for j in range(3)]
   w.writerow([i,n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],*[format(v,'.9g') for v in xyz]])

if __name__=='__main__':
 render(ROOT/'SPURV-0375.step',ROOT/'SPURV-0375.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
