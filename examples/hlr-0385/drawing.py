"""Actual civil educational one-sheet, no assigned manufacturing requirements."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(100+2*p[0],110-2*p[1])
T=lambda p:(100+2*p[0],320-2*p[1])
D=lambda p:(500+2*p[0],180-2*p[1])
A=lambda p:(250+2*p[0],440-2*p[1])
B=lambda p:(390+2*p[0],440-2*p[1])
V=lambda p:(620+2*p[0],440-2*p[1])
MAP=dict(F=F,T=T,D=D,A=A,B=B,V=V)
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
for y,o in [(70,(0,-1)),(0,(0,1))]:
 tip=add(T((28,y)),o,12.5 if y==0 else 2.5);d=(1,0);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'А',anchor))
for y,lab in [(43,'Б'),(36,'В')]:
 for x,o in [(0,(-1,0)),(100,(1,0))]:
  tip=add(T((x,y)),o,12.5 if lab=='В' else 2.5);d=(0,-1);anchor=add(add(tip,d,-15),o,9)
  if lab=='Б':anchor=add(tip,o,10)
  MARKS.append((tip,d,o,lab,anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
LEADS=[
 (T((28+9/math.sqrt(2),9/math.sqrt(2))),(184,292),(204,292),'R9'),
 (T((92,50.5)),(270,206),(252,206),'V'),
 (T((50,32)),(200,265),(218,265),'P')]
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — нижний передний левый угол.',
'C: центр (28;0), радиус на виде; вырез сквозной.',
'V: вершины (100;38), (100;58), (84;43).',
'V: вырез сквозной; P: карман глухой.',
'P: вершины XY (38;32), (62;32), (46;52).',
'Z дна в этих вершинах соответственно 7; 13; 9.',
'Дно P плоское; высота Z изменяется линейно.',
'А–А: X=28; Б–Б: Y=43; В–В: Y=36.']
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
AXES=[((156,324),(156,298),(156,320)),((556,176),(556,202),(556,180))]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','V'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,q,o,lab,anchor in MARKS:
  if mut=='crowded_BV' and lab=='В':tip=add(tip,o,-10)
  if mut=='crowded_axis_A' and lab=='А' and o==(0,1):tip=add(tip,o,-10)
  mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',180,390),('Б–Б',490,390),('В–В',720,390),('Д',600,158)]:s.text(x,y,t,7)
 view_arrow(s,(190,128),(0,-1),'Д',(173,137))
 s.hd(100,300,54,74,74,'100')
 s.vd(67,74,110,100,100,'18')
 s.vd(67,180,320,100,100,'70')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=(c,),width=.3)
 s.text(60,470,'Координаты открытых вырезов и дна',5,False)
 for i,t in enumerate(TABLE):s.text(60,483+9*i,t if mut!='wrong_floor' or i!=5 else t.replace('13','14'),3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision=R['revision'],mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0385.step',ROOT/'SPURV-0385.pdf')
