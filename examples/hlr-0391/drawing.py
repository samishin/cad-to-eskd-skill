"""Actual civil educational one-sheet, no assigned manufacturing requirements."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(160+2*p[0],145-2*p[1])
T=lambda p:(160+2*p[0],310-2*p[1])
D=lambda p:(400+2*p[0],145-2*p[1])
A=lambda p:(160+2*p[0],430-2*p[1])
B=lambda p:(380+2*p[0],430-2*p[1])
V=lambda p:(600+2*p[0],430-2*p[1])
G=lambda p:(660+2*p[0],145-2*p[1])
MAP=dict(F=F,T=T,D=D,A=A,B=B,V=V,G=G)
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
for z,lab in [(18,'А'),(36,'Б'),(4,'В')]:
 for x,o in [(128,(-1,0)),(224,(1,0))]:
  tip=add((x,145-2*z),o,2.5);d=(0,1);anchor=add(add(tip,d,-9 if lab=='Б' else -16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
th=math.radians(26);u=(math.cos(th),-math.sin(th));dd=(-math.sin(th),-math.cos(th))
for r,o in [(26,tuple(-v for v in u)),(36,u)]:
 tip=add((160,310),u,2*r);anchor=add(add(tip,dd,-14),o,9);MARKS.append((tip,dd,o,'Г',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. * Размер для справок.','2. Материал, масса, допуски,','    шероховатость и технология не заданы.','3. Учебная КД. Не для производства.']
TABLE=['Углы от +X против часовой стрелки на виде сверху.',
'Начало Z — нижний торец. Z — мм; углы — градусы.']
ROWS=[('Вырез','Угол начала','Угол конца','Z начала','Z конца'),('A','20°','32°','12','24'),('B','110°','120°','32','40'),('C','55°','65°','0','8')]
COLS=(90,135,205,275,330,385)
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
def unit(a):q=math.radians(a);return (math.cos(q),-math.sin(q))
RAD=[(add((160,310),unit(78),60),add((160,310),unit(78),36),(195,310-36*math.sin(math.radians(78))),'R30'),
(add((160,310),unit(104),64),add((160,310),unit(104),76),(165,310-76*math.sin(math.radians(104))),'R32')]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','D'):outline(s,gs[n],MAP[n])
 for n in ('A','B','V','G'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,q,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',190,352),('Б–Б',410,352),('В–В',630,352),('Г–Г',690,25),('Д',430,25)]:s.text(x,y,t,7)
 view_arrow(s,(275,117),(-1,0),'Д',(288,105))
 s.vd(95,49,145,128,128,'48')
 for a,b,c,t in RAD:s.leader(a,b,c,t if mut!='wrong_radius' or t!='R30' else 'R31')
 # Angular dimension from two true radial limit planes, actual tangent arrows.
 C=(160,310);r=94
 for a in (0,120):s.line(add(C,unit(a),64),add(C,unit(a),96),.3)
 s.arc(*C,r,0,120,.3)
 s.arrow(*add(C,unit(0),r),0,1);s.arrow(*add(C,unit(120),r),-math.sqrt(3)/2,.5)
 s.text(*add(C,unit(60),102),'120°' if mut!='wrong_angle' else '121°',3.5)
 if mut!='missing_axes':
  for fn in (T,A,B,V):
   q=fn((0,0));draw_center(s,(q[0]-8,q[1]),(q[0]+8,q[1]),anchors=(q,),width=.3);draw_center(s,(q[0],q[1]-8),(q[0],q[1]+8),anchors=(q,),width=.3)
 s.text(174,314,'+X',3.5);s.hd(720,724,34,49,49,'2*',short=True)
 s.text(90,455,'Координаты вырезов (не развёртка)',5,False)
 for x in COLS:s.line((x,466),(x,510),.3)
 for i in range(5):s.line((90,466+11*i),(385,466+11*i),.3)
 for i,row in enumerate(ROWS):
  for j,t in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,474+11*i,t if mut!='wrong_table' or (i,j)!=(2,1) else '111°',3.5)
 for i,t in enumerate(TABLE):s.text(90,522+8*i,t,3.5,False)
 s.text(90,544,'Все вырезы сквозь толщину. A замкнут; B и C открыты на разных краях.',3.5,False)
 s.text(90,552,'A — А–А (Z=18); B — Б–Б (Z=36); C — В–В (Z=4). Г–Г: угол 26°.',3.5,False)
 for i,t in enumerate(NOTES):s.text(652,505+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision=R['revision'],mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0391.step',ROOT/'SPURV-0391.pdf')
