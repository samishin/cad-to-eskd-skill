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
T=lambda p:(85+2*p[0],210-2*p[1])
B=lambda p:(475+2*p[0],210-2*p[1])
A=lambda p:(85+2*p[0],340-2*p[1])
K=lambda p:(475+2*p[0],340-2*p[1])
@lru_cache(maxsize=3)
def actual(path,ph,alt,ah):
 a,d=read_occurrences(path);b,e=read_occurrences(alt);return views(a,d,b,e)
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
MARKS=[((201,54),(-1,0),(0,-1),'А',(216,49)),((201,226),(-1,0),(0,1),'А',(216,234)),((661,54),(-1,0),(0,-1),'Б',(676,49)),((661,226),(-1,0),(0,1),'Б',(676,234))]
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8);s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.3);s.line(el,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
POS=[(T((15,40)),(65,49),(45,49),1),(T((55,32)),(270,51),(300,51),2)]
TCOLS=(85,165,245,325,405)
ROWS=[('Положение','X, мм','Y, мм','Z, мм'),('А','40','25','8'),('Б','75','25','8')]
NOTES=['1. * Размеры для справок.',
'2. Положения А и Б — отдельные',
'    статические конфигурации поз. 1 и 2.',
'3. Состав изделия в спецификации один.',
'4. Детальные листы .001 и .002 — учебные.',
'5. Посадки, крепление, движение, нагрузки,',
'    материал и технология не заданы.',
'6. Учебная КД. Не для производства.']
def render(step,alternate,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 f,b,a,k=view_data or actual(str(Path(step).resolve()),sha(step),str(Path(alternate).resolve()),sha(alternate))
 outline(s,f,T);outline(s,f if mut=='alternate_actual_A' else b,B)
 for (g,sec),fn,tag in [(a,A,'A'),(k,K,'B')]:
  if mut=='swap_cuts':g,sec=k if tag=='A' else a
  for n,z in sec.items():
   if n=='P2_BRACKET' and mut=='missing_hatch':continue
   hatch(s,z,fn,1 if n=='P1_BASE' or mut=='same_hatch' else -1)
  if mut=='section_only' and tag=='A':
   for z in sec.values():outline(s,z,fn,('section',))
  else:outline(s,g,fn)
 s.text(225,31,'Положение А',5);s.text(615,37,'Положение Б. Те же поз. 1, 2' if mut!='wrong_B_caption' else 'Новый кронштейн',5)
 s.text(155,278,'А–А' if mut!='wrong_cut_label' else 'Б–Б',7);s.text(545,278,'Б–Б',7)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for anchor,el,end,n in POS:pos(s,anchor,el,end,1 if mut=='wrong_position' and n==2 else n)
 s.hd(85,365,252,210,210,'140*' if mut!='wrong_length' else '141*');s.vd(405,70,210,365,365,'70*')
 s.vd(250,290,340,185,225,'25*')
 rows=list(ROWS)
 if mut=='wrong_B_table':rows[2]=('Б','40','25','8')
 s.text(85,383,'Номинальные координаты начала поз. 2',4.2,False)
 s.text(85,392,'От угла планки; начало поз. 2 — по листу .002.',3.5,False)
 for x in TCOLS:s.line((x,402),(x,435),.3)
 for i in range(4):s.line((TCOLS[0],402+11*i),(TCOLS[-1],402+11*i),.3)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((TCOLS[j]+TCOLS[j+1])/2,410+11*i,tx,3.5)
 s.text(85,448,'Плоскость номинального контакта Z=8.',3.5,False)
 s.text(85,457,'Оба состояния имеют один и тот же состав.',3.5,False)
 s.text(85,466,'Разрезы: А–А при X=58; Б–Б при X=93.',3.5,False)
 for i,tx in enumerate(NOTES):s.text(652,465+8*i,tx if mut!='fake_motion' or i!=5 else '5. Допускается ход кронштейна 35 мм.',3.5,False)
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
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0364 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,k in enumerate(('P1','P2')):
  row=R['definitions'][k];y=65.6+8*i
  s.text(23,y,'А3' if mut=='wrong_detail_format' and i==1 else 'А2',2.7)
  s.text(36,y,str(i+1),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and i==1 else 1),3.4)
  s.text(184,y,'Учебн.' if mut!='fake_release' else 'Выпущен',2.4,False)
 if mut=='fake_fastener':s.text(36,89.6,'3',3.4);s.text(112,89.6,'Болт',3.3,False);s.text(178,89.6,'2',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([i,'Детали',R['definitions'][k]['designation'],R['definitions'][k]['name'],1] for i,k in enumerate(('P1','P2'),1))
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([i,n,R['definitions'][k]['designation']] for i,(k,n) in enumerate((('P1','P1_BASE'),('P2','P2_BRACKET')),1))
def state_bom(path,step,state):
 inv=read_inventory(Path(step));leaves=[q for q in inv['occurrences'] if q['kind']=='leaf'];assert len(leaves)==2
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Состояние','Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','Кол.','X, мм','Y, мм','Z, мм'))
  for i,(k,n) in enumerate((('P1','P1_BASE'),('P2','P2_BRACKET')),1):
   q=next(z for z in leaves if z['occurrence_name_observed']==n);xyz=[q['world_matrix_mm'][j][3] for j in range(3)]
   w.writerow([state,i,n,q['definition_label'],'/'.join(q['address_xcaf']),R['definitions'][k]['designation'],1,*[format(v,'.9g') for v in xyz]])
if __name__=='__main__':
 render(ROOT/'SPURV-0365.step',ROOT/'alternate-B.step',ROOT/'SPURV-0365.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
 state_bom(ROOT/'state-A-bom.csv',ROOT/'SPURV-0365.step','A');state_bom(ROOT/'state-B-bom.csv',ROOT/'alternate-B.step','B')
