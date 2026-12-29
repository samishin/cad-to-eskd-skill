"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R as REQ,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(60+2*p[0],155-2*p[1])
L=lambda p:(410+2*p[0],155-2*p[1])
R=lambda p:(470+2*p[0],155-2*p[1])
# R is a drawing mapping; use raw requirement under REQ.
A=lambda p:(640+2*p[0],155-2*p[1])
T=lambda p:(60+2*p[0],340-2*p[1])
D=lambda p:(260+2*p[0],212-2*p[1])
G=lambda p:(460+2*p[0],340-2*p[1])
E=lambda p:(650+2*p[0],212-2*p[1])
B=lambda p:(195+2*p[0],475-2*p[1])
C=lambda p:(420+2*p[0],475-2*p[1])
V=lambda p:(480+2*p[0],475-2*p[1])
MAP=dict(F=F,L=L,R=R,A=A,T=T,D=D,G=G,E=E,B=B,C=C,V=V)
@lru_cache(maxsize=3)
def actual(path,digest):return views(read_model(path))
def segments(data,keys):
 seen=set()
 for k in keys:
  for row in data[k]:
   for a,b in zip(row,row[1:]):
    key=tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
    if key not in seen and math.dist(a,b)>1e-8:seen.add(key);yield a,b
def outline(s,g,fn,keys=('sharp','silhouette')):
 for a,b in segments(g,keys):s.line(fn(a),fn(b),.60)
def hatch(s,loops,fn):
 path=s.c.beginPath()
 for row in loops:
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
 s.c.restoreState()
def add(p,d,L):return(p[0]+L*d[0],p[1]+L*d[1])
MARKS=[]
def pair(fn,ends,outs,d,lab):
 for p,o in zip(ends,outs):
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-16),o,8);MARKS.append((tip,d,o,lab,anchor))
pair(T,[(0,10),(90,10)],[(-1,0),(1,0)],(0,-1),'А')
pair(T,[(10,0),(10,64)],[(0,1),(0,-1)],(1,0),'Б')
pair(D,[(0,-44),(90,-44)],[(-1,0),(1,0)],(0,-1),'В')
pair(D,[(0,-29),(90,-29)],[(-1,0),(1,0)],(0,1),'Г')
pair(F,[(0,16),(90,16)],[(-1,0),(1,0)],(0,1),'Д')
pair(L,[(0,8),(-64,8)],[(1,0),(-1,0)],(0,-1),'Е')
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
LABELS=[('А–А',730,178),('Б–Б',131,499),('В–В',330,499),('Г–Г',570,499),('Д–Д',550,364),('Е–Е',740,364),('Ж',346,65),('И',534,65),('К',350,198)]
ROWS=[('Полость','6–84','6–58','0–34'),('Окно','0–16','0–14','10–22'),('Вырез','80–90','38–50','0–15'),('Карман','44–60','22–36','37–40')]
TABLE=['Координаты от наружного угла X0, Y0, Z0.',
'На главном виде +X вправо, +Z вверх.',
'Вид сверху: +X вправо, +Y вверх.',
'Ж — слева (X0); И — справа (X90); К — снизу.',
'Окно — единое, через две смежные стенки.',
'Вырез выходит к нижней кромке и в полость.',
'Карман: Z пола = 37+(X-44)/8; Z верха = 40.',
'А–А Y10; Б–Б X10; В–В Y44; Г–Г Y29.',
'Д–Д Z16; Е–Е Z8. Задние контуры без штриховки.',
'* Размер для справок.']
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# Additional view arrows at adjacent flat contour, independent of cut marks.
ARROWS=[((60,86),(1,0),'Ж',(43,75)),((240,86),(-1,0),'И',(256,75)),((147,156),(0,-1),'К',(157,176))]
DIMH=[(60,240,54,75,75,'90'),(282,410,47,75,75,'64'),(640,652,62,75,87,'6*'),(480,512,380,395,395,'44'),(568,600,380,395,395,'16')]
DIMH=DIMH[:3]  # remaining feature addresses via the coordinate scheme, not redundant dimensions
DIMV=[(625,75,155,640,640,'40')]
# Address labels attached to actual cut contours; source coordinate scheme provides unique nominal bounds.
LEADS=[(A((16,16)),(680,204),(705,204),'Окно'),(C((-84,13)),(445,435),(457,435),'Вырез'),(V((52,38)),(620,389),(640,389),'Карман')]
def slope(s,mut):
 # Acute tip leftwards: descending floor surface to left; open sign §5.42.
 a=(603,378.5);z=1 if mut!='slope_sign' else -1
 s.line(a,(603+6*z,378.5),.30);s.line(a,(603+6*z,375.5),.30)
 s.text(624,378.5,'1:8' if mut!='wrong_slope' else '1:7',3.5)
 tip=V((52,38));k=(599,380)
 s.line(tip,k,.30);s.line(k,(636,380),.30)
 dx,dy=tip[0]-k[0],tip[1]-k[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(REQ['designation']+' — '+REQ['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','L','R','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','C','V','G','E'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if mut=='no_rear_G' and n=='G' else g['full'],MAP[n])
 if mut=='false_gap_hatch':hatch(s,[[(1,1),(5,1),(5,5),(1,5),(1,1)]],G)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in LABELS:s.text(x,y,t,7)
 for a in ARROWS:view_arrow(s,*a)
 for x0,x1,y,e0,e1,t in DIMH:s.hd(x0,x1,y,e0,e1,t)
 for x,y0,y1,e0,e1,t in DIMV:s.vd(x,y0,y1,e0,e1,t)
 # Coordinate table as explicit authorial geometry scheme, not a normative hole table.
 xs=[62,114,155,196,237];y0=512
 rows=[('Зона','X','Y','Z')]+ROWS
 for x in xs:s.line((x,y0),(x,y0+8*len(rows)),.3)
 for i in range(len(rows)+1):s.line((xs[0],y0+8*i),(xs[-1],y0+8*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):
   if mut=='wrong_window_address' and i==2 and j==1:t='0–15'
   s.text((xs[j]+xs[j+1])/2,y0+8*i+6,t,3.5)
 for i,t in enumerate(TABLE):s.text(256,512+7*i,t,3.5,False)
 slope(s,mut)
 if mut=='glyph_collision':s.line((256,510),(330,510),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=REQ['designation'],name=REQ['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0405.step',ROOT/'SPURV-0405.pdf')
