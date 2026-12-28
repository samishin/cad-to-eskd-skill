"""One fixed assembly sheet A1, explicit static A/B, actual full cuts through A."""
import math,csv,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
from assembly_intake import read_inventory
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
T=lambda p:(85+2*p[0],210-2*p[1])
B=lambda p:(480+2*p[0],210-2*p[1])
A=lambda p:(85+2*p[0],310-2*p[1])
K=lambda p:(480+2*p[0],310-2*p[1])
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
 for k in (range(0,1450,4) if sg>0 else range(-594,842,5)):s.line((k,0),(k+(-594 if sg>0 else 594),594),.3)
 s.c.restoreState()
def add(p,d,L):return(p[0]+L*d[0],p[1]+L*d[1])
# Cut stroke outward to 2.5 mm beyond arrow tip; >=8 mm full stroke; inward to 5.5.
MARKS=[((65,110),(0,-1),(-1,0),'А',(50,122)),((345,110),(0,-1),(1,0),'А',(354,124)),((249,44),(-1,0),(0,-1),'Б',(264,39)),((249,228),(-1,0),(0,1),'Б',(264,236))]
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3.0 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1)
 s.text(*anchor,lab,7)
def pos(s,anchor,el,end,n):
 s.line(anchor,el,.3);s.line(el,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((el[0]+end[0])/2,el[1]-1.5,str(n),5)
POS=[(T((10,65)),(67,49),(45,49),1),(T((88,56)),(284,48),(308,48),2)]
TCOLS=(40,100,158,216,278,345)
TROWS=[('Положение','X центра, мм*','Y центра, мм*','Приёмник','Угол*'),('А','84,5','49','KX','0°'),('Б','83','52,5','KY','90°')]
NOTES=['1. * Размеры для справок.',
'2. Положения А и Б — отдельные',
'    статические конфигурации поз. 1 и 2.',
'3. Состав изделия в спецификации один.',
'4. Посадка, удержание, движение, нагрузка,',
'    материал и технология не заданы.',
'5. Учебная КД. Не для производства.']
def centers(s,fn,st,scale=2):
 c=fn((82,50));b=fn(tuple(st['expected_eccentric_bore_world_xy']))
 # Actual separate nominal centers of insert/seat and eccentric bore. Short bore marks clear nearby circle.
 for q,L in ((c,12*scale),(b,4.25*scale)):
  s.center((q[0]-L,q[1]),(q[0]+L,q[1]),anchors=[q]);s.center((q[0],q[1]-L),(q[0],q[1]+L),anchors=[q])
D=lambda p:(438+5*(p[0]-82),402-5*(p[1]-50))
E=lambda p:(615+5*(p[0]-82),402-5*(p[1]-50))
DETAILS=((T,(249,110),(281,139),(306,139),'В',D),(B,(644,110),(685,76),(713,76),'Г',E))
def detail_geometry(g):
 return {k:[row for row in g[k] if all(math.dist(p,(82,50))<14.5+1e-8 for p in row)] for k in ('sharp','silhouette')}
def detail(s,g,fn,lab):
 outline(s,detail_geometry(g),fn)
 s.text(fn((82,50))[0],327,lab+' (5:1)',7)
def detail_mark(s,c,el,end,lab):
 rr=29;s.circle(*c,rr,.30)
 dx,dy=el[0]-c[0],el[1]-c[1];m=math.hypot(dx,dy);p=(c[0]+rr*dx/m,c[1]+rr*dy/m)
 s.line(p,el,.3);s.line(el,end,.3);s.text((el[0]+end[0])/2,el[1]-1.5,lab,7)
def render(step,alternate,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 f,b,a,k=view_data or actual(str(Path(step).resolve()),sha(step),str(Path(alternate).resolve()),sha(alternate))
 outline(s,f,T);outline(s,f if mut=='alternate_actual_A' else b,B)
 for (g,sec),fn,tag in ((a,A,'A'),(k,K,'B')):
  for n,z in sec.items():
   if n=='P2_ECC_INSERT' and mut=='missing_hatch':continue
   hatch(s,z,fn,1 if n=='P1_PLATE' else -1)
  if mut=='section_only' and tag=='B':
   for z in sec.values():outline(s,z,fn,('section',))
  else:outline(s,g,fn)
 s.text(205,31,'Положение А',5);s.text(600,37,'Положение Б (90°)' if mut!='wrong_B_caption' else 'Положение А (0°)',5)
 s.text(205,272,'А–А' if mut!='wrong_cut_label' else 'Б–Б',7);s.text(555,272,'Б–Б',7)
 centers(s,T,R['configurations'][0]);centers(s,B,R['configurations'][1] if mut!='wrong_B_center' else R['configurations'][0])
 for idx,(fn,c,el,end,lab,dfn) in enumerate(DETAILS):
  detail_mark(s,c,el,end,lab);g=f if idx==0 or mut=='wrong_B_detail' else b
  detail(s,g,dfn,lab);centers(s,dfn,R['configurations'][idx],scale=5)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for anchor,el,end,n in POS:pos(s,anchor,el,end,1 if mut=='wrong_position' and n==2 else n)
 s.hd(85,325,252,210,210,'120*' if mut!='wrong_length' else '121*');s.vd(365,60,210,325,325,'75*')
 s.vd(350,294,310,325,325,'8*')
 # Selected actual coordinates of the eccentric through-bore, not inferred fits/datum or movement.
 rows=list(TROWS)
 if mut=='wrong_B_table':rows[2]=('Б','84,5','49','KY','90°')
 s.text(40,373,'Эксцентричный проход поз. 2 — координаты центра',4.2,False)
 s.text(40,382,'X, Y от нижнего левого угла планки; угол от +X.',3.5,False)
 for x in TCOLS:s.line((x,391),(x,424),.3)
 for i in range(4):s.line((TCOLS[0],391+11*i),(TCOLS[-1],391+11*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((TCOLS[j]+TCOLS[j+1])/2,399+11*i,t,3.5)
 s.text(40,438,'Проход Ø6*; центр гнезда (82; 50), мм*.',3.5,False)
 s.text(40,447,'KX — приёмник по +X; KY — по +Y.',3.5,False)
 s.text(40,456,'Одна планка и одна вставка в каждом состоянии.',3.5,False)
 for i,t in enumerate(NOTES):s.text(652,477+8.5*i,t if mut!='fake_motion' or i!=4 else '4. Допускается свободное вращение.',3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True)
 s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' — Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
 heading(33.6,'Документация')
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0358 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,row in enumerate(R['parts']):
  y=65.6+8*i;s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and i==1 else 1),3.4)
  s.text(184,y,'Не выпущ.' if mut!='fake_release' else 'Выпущен',2.4,False)
 if mut=='fake_weld_part':s.text(36,89.6,'4',3.4);s.text(112,89.6,'Сварной шов',3.3,False);s.text(178,89.6,'2',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
def state_bom(path,step,state):
 inv=read_inventory(Path(step));leaves=[q for q in inv['occurrences'] if q['kind']=='leaf'];assert len(leaves)==2
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Состояние','Поз.','Вхождение XCAF','Определение XCAF','Адрес XCAF','Обозначение','Кол.'))
  for part in R['parts']:
   matches=[q for q in leaves if q['occurrence_name_observed'] in part['occurrences']];assert len(matches)==1
   q=matches[0];w.writerow([state,part['position'],q['occurrence_name_observed'],q['definition_label'],'/'.join(q['address_xcaf']),part['designation'],1])
if __name__=='__main__':
 render(ROOT/'SPURV-0359.step',ROOT/'alternate-B.step',ROOT/'SPURV-0359.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
 state_bom(ROOT/'state-A-bom.csv',ROOT/'SPURV-0359.step','A');state_bom(ROOT/'state-B-bom.csv',ROOT/'alternate-B.step','B')
