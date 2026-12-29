"""Actual civil educational one-sheet, no assigned manufacturing requirements."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops,cut_hatch
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(100+2*p[0],76-2*p[1])
T=lambda p:(100+2*p[0],280-2*p[1])
A=lambda p:(100+2*p[0],378-2*p[1])
B=lambda p:(620+2*p[0],378-2*p[1])
MAP=dict(F=F,T=T,A=A,B=B)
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
th=math.pi/6;u=(math.cos(th),-math.sin(th));d=(-math.sin(th),-math.cos(th))
# View direction -Y for A; screen arrows toward retained material (up).
MARKS=[((97.5,200),(0,-1),(-1,0),'А',(83,219)),((342.5,200),(0,-1),(1,0),'А',(355,219))]
for t,o in [(-50,tuple(-v for v in u)),(35/math.cos(th),u)]:
 p=add(T((85,25)),u,2*t);tip=add(p,o,2.5/abs(o[1] if t<0 else o[0]))
 # Standard outside distance 2.5 measured along trace, not normal.
 tip=add(p,o,2.5);anchor=add(add(tip,d,-17),o,9)
 MARKS.append((tip,d,o,'Б',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# Labels only link geometrical contours to independent complete coordinate definitions.
LEADS=[(T((35,46)),(166,165),(152,165),'L'),(T((85+10*math.cos(-math.pi/4)*math.cos(th)-6*math.sin(-math.pi/4)*math.sin(th),25+10*math.cos(-math.pi/4)*math.sin(th)+6*math.sin(-math.pi/4)*math.cos(th))),(291,260),(313,260),'E'),(T((82+7/math.sqrt(2),60+7/math.sqrt(2))),(300,144),(320,144),'R ⌀14')]
# True ellipse axes: non-dimensional center lines anchored at actual center.
AXES=[(T((85-12*math.cos(th),25-12*math.sin(th))),T((85+12*math.cos(th),25+12*math.sin(th))),T((85,25))),
(T((85+8*math.sin(th),25-8*math.cos(th))),T((85-8*math.sin(th),25+8*math.cos(th))),T((85,25))),
((246,160),(282,160),(264,160)),((264,142),(264,178),(264,160))]
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y — левый нижний угол вида сверху.',
'L: x от 20 до 50; y0 = 40; u = (x-35)/15.',
'Верх L: y = 40 + 6(1-u^2); низ L: y = 40 - 4(1-u^2).',
'Вершины L (20;40), (50;40) острые; скругления не заданы.',
'E: центр (85;25), оси 20 × 12, большая ось под 30° к +X.',
'R: центр (82;60); диаметр указан на виде.',
'Все три отверстия сквозные. Вырез N открыт влево.',
'N: X = 0..10, Y = 30..40.',
'А–А: y=40; грань N совпадает с секущей и не штрихуется.']
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 m=read_model(step);gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T'):outline(s,gs[n],MAP[n])
 for n in ('A','B'):
  g=gs[n]
  loops=cut_hatch(g,m) if n=='A' else closed_loops(g['section'])
  if mut=='hatch_N' and n=='A':loops=loops+[[(0,0),(10,0),(10,8),(0,8),(0,0)]]
  if mut!='missing_hatch':hatch(s,loops,MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
  if n=='A' and mut!='omit_N_boundary':s.line(A((10,0)),A((10,8)),.60)
 for m in MARKS:
  tip,q,o,lab,anchor=m;mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 s.text(220,338,'А–А',7);s.text(610,338,'Б–Б',7)
 for a,b,c in AXES:
  if mut!='no_axes':draw_center(s,a,b,anchors=(c,),width=.3)
 s.hd(100,340,100,76,76,'120')
 s.vd(67,120,280,100,100,'80')
 s.vd(365,60,76,340,340,'8' if mut!='wrong_thickness' else '9')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 s.text(93,295,'X, Y = 0',3.5)
 s.text(430,110,'Координаты и формы контуров',5,False)
 for i,x in enumerate(TABLE):s.text(430,125+9*i,x if mut!='wrong_E_angle' or i!=4 else x.replace('30°','31°'),3.5,False)
 for i,x in enumerate(NOTES):s.text(652,512+7*i,x,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision=R['revision'],mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0379.step',ROOT/'SPURV-0379.pdf')
