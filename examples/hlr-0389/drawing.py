"""Actual civil educational one-sheet, no assigned manufacturing requirements."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(100+2*p[0],130-2*p[1])
T=lambda p:(100+2*p[0],320-2*p[1])
RMAP=lambda p:(40+2*p[0],130-2*p[1])
# right view (observer +X) explicitly separate arrow; placed on upper right.
RMAP=lambda p:(470+2*p[0],130-2*p[1])
A=lambda p:(390+2*p[0],320-2*p[1])
B=lambda p:(660+2*p[0],320-2*p[1])
V=lambda p:(100+2*p[0],500-2*p[1])
G=lambda p:(390+2*p[0],445-2*p[1])
MAP=dict(F=F,T=T,R=RMAP,A=A,B=B,V=V,G=G)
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
for y,lab in [(25,'А'),(57,'Г')]:
 for x,o in [(100,(-1,0)),(300,(1,0))]:
  tip=add(T((0,y)),(0,0),0);tip=add((x,tip[1]),o,2.5);d=(0,-1);anchor=add(add(tip,d,-16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
for y,o in [(70,(0,-1)),(0,(0,1))]:
 tip=add(T((94,y)),o,2.5);d=(-1,0);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'Б',anchor))
for x,o in [(100,(-1,0)),(300,(1,0))]:
 tip=add((x,102),o,2.5);d=(0,1);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'В',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — нижний передний левый угол.',
'S: центр сферы (30;25;32). Радиус на А–А.',
'Нижняя точка Z=22 (справочно); устье при Z=30.',
'E: центр Y=50, Z=14; оси эллипса 16 × 10.',
'E: глубина по В–В; плоский конец.',
'N: вершины (0;50), (0;65), (12;57), вырез сквозной.',
'S, E глухие и раздельны.']
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# Real spherical radius from actual theoretical center, opposite ray emerges above.
RAD=(A((30-10/math.sqrt(2),32-10/math.sqrt(2))),A((30,32)),(470,236),(520,236))
LEADS=[(T((12,57)),(139,190),(154,190),'N'),(RMAP((50-8/math.sqrt(2),14+5/math.sqrt(2))),(548,80),(525,80),'E')]
AXES=[]
for fn,x,y,rx,ry in [(T,30,25,math.sqrt(96),math.sqrt(96)),(RMAP,50,14,8,5),(B,50,14,8,5)]:
 c=fn((x,y));AXES.extend([((c[0]-2*rx-4,c[1]),(c[0]+2*rx+4,c[1]),c),((c[0],c[1]-2*ry-4),(c[0],c[1]+2*ry+4),c)])
AXES.extend([((450,250),(450,280),(450,256)),((272,400),(304,400),(288,400))])
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','R'):outline(s,gs[n],MAP[n])
 for n in ('A','B','V','G'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,q,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',480,213),('Б–Б',730,213),('В–В',200,351),('Г–Г',480,365),('Д',540,53)]:s.text(x,y,t,7)
 view_arrow(s,(325,115),(-1,0),'Д',(339,103))
 s.hd(100,300,48,70,70,'100');s.vd(67,70,130,100,100,'30');s.vd(67,180,320,100,100,'70')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 tip,center,bend,end=RAD;s.leader(tip,bend,end,'Сфера R10' if mut!='wrong_sphere' else 'R10')
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=(c,),width=.3)
 s.hd(276,300,392,384,384,'12' if mut!='wrong_depth' else '13')
 s.text(400,474,'Координаты выемок',5,False)
 for i,t in enumerate(TABLE):s.text(400,487+7*i,t if mut!='wrong_E' or i!=3 else t.replace('16 × 10','15 × 10'),3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision=R['revision'],mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0389.step',ROOT/'SPURV-0389.pdf')
