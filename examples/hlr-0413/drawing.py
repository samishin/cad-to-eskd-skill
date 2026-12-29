"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(145+2*p[0],165-2*p[1])
J=lambda p:(350+2*p[0],165-2*p[1])
A=lambda p:(550+2*p[0],165-2*p[1])
B=lambda p:(745+2*p[0],165-2*p[1])
T=lambda p:(145+2*p[0],305-2*p[1])
D=lambda p:(350+2*p[0],305-2*p[1])
V=lambda p:(550+2*p[0],335-2*p[1])
G=lambda p:(745+2*p[0],335-2*p[1])
MAP=dict(F=F,J=J,A=A,B=B,T=T,D=D,V=V,G=G)
@lru_cache(maxsize=3)
def actual(path,digest):return views(read_model(path))
def segments(data,keys):
 seen=set()
 for k in keys:
  for row in data[k]:
   # OCC HLR emits several projected straight edges as sampled curves.
   # Collapse only physically collinear actual rows, never approximate a curve.
   if len(row)>2 and math.dist(row[0],row[-1])>1e-8:
    a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy)
    if max(abs((q[0]-a[0])*dy-(q[1]-a[1])*dx)/m for q in row)<1e-7:row=[a,b]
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
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,lab,anchor))
pair(T,[(-34,0),(34,0)],[(-1,0),(1,0)],(0,-1),'А')
pair(D,[(0,-34),(0,34)],[(0,1),(0,-1)],(-1,0),'Б')
r=math.sqrt(427)
pair(T,[(27,-r),(27,r)],[(0,1),(0,-1)],(-1,0),'В')
r=math.sqrt(795)
pair(D,[(-r,19),(r,19)],[(-1,0),(1,0)],(0,1),'Г')
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
LABELS=[('А–А',550,211),('Б–Б',745,211),('В–В',550,381),('Г–Г',745,381),('Д',350,110),('Е',350,221)]
TABLE=['Начало X, Y, Z — центр нижнего торца.',
'На виде сверху X вправо, Y вверх; на виде Е Y вниз.',
'Выборка 1: ось X, Y=0, Z=20; полость R5.',
'Плоский закрытый торец X=22; выход к наружной стенке.',
'Выборка 2: ось Y, X=0, Z=0; полость R4.',
'Плоские остановы Y=-24 и Y=-14.',
'О1, О2 — отдельные сквозные отверстия.',
'Выборки не соединены между собой и с отверстиями.',
'А–А: Y=0; Б–Б: X=0; В–В: X=27; Г–Г: Y=-19.',
'Г–Г пересекает О2 вне его оси.',
'Полные разрезы, задние контуры без штриховки.',
'* Размер для справок.']
ROWS=[('О1','-23','12','6'),('О2','-16','-21','5')]
LEADS=[
 (T((-23-3/math.sqrt(2),12+3/math.sqrt(2))),(66,244),(49,244),'О1'),
 (T((-16-2.5/math.sqrt(2),-21-2.5/math.sqrt(2))),(89,393),(70,393),'О2'),
 (V((3,16)),(537,278),(516,278),'R5'),
 (G((2.4,3.2)),(730.6,354.2),(708,354.2),'R4')]
# Exact R5 radial line through (550,295): tip (556,303), external elbow (537,277.6667).
LEADS[2]=(V((3,16)),(537,295-13*4/3),(516,295-13*4/3),'R5')
AXES=[]
def axes(fn,extent,holes):
 cx,cy=fn((0,0));AXES.append(((cx-extent[0],cy),(cx+extent[1],cy),((cx,cy),)))
 AXES.append(((cx,cy-extent[2]),(cx,cy+extent[2]),((cx,cy),)))
 for x,y,r in holes:
  px,py=fn((x,y));AXES.append(((px-2*r-3,py),(px+2*r+3,py),((px,py),)))
  AXES.append(((px,py-2*r-3),(px,py+2*r+3),((px,py),)))
axes(T,(62,62,72),[(-23,12,3),(-16,-21,2.5)])
axes(D,(72,72,62),[(-23,-12,3),(-16,21,2.5)])
for fn in (F,J,A,B,V,G):
 x,y=fn((0,0));AXES.append(((x,y-45),(x,y+5),((x,y-20),)))
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
DAR=((214,144),(-1,0),'Д',(232,136))
EAR=((163,166),(0,-1),'Е',(176,176))
def grid(s,x,y0,rows,mut):
 for v in x:s.line((v,y0),(v,y0+8*len(rows)),.3)
 for i in range(len(rows)+1):s.line((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):
   if mut=='wrong_hole_address' and row[0]=='О1' and j==1:t='-22'
   s.text((x[j]+x[j+1])/2,y0+8*i+6,t,3.5)
DIMH=[(77,213,193,165,165,'⌀68'),(530,570,190,165,165,'⌀20'),(697,717,190,165,165,'10*')]
DIMV=[(50,125,165,77,77,'20')]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','J','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','V','G'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(gs['V']['section'] if mut=='wrong_G_hatch' and n=='G' else g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if mut=='no_rear_V' and n=='V' else g['full'],MAP[n])
 if mut=='false_gap_hatch':hatch(s,[[(24,5),(30,5),(30,10),(24,10),(24,5)]],V)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in LABELS:s.text(x,y,t,7)
 for a in (DAR,EAR):view_arrow(s,*a)
 for x0,x1,y,e0,e1,t in DIMH:s.hd(x0,x1,y,e0,e1,t)
 for x,y0,y1,e0,e1,t in DIMV:s.vd(x,y0,y1,e0,e1,t)
 for a,b,c,t in LEADS:s.leader(a,b,c,'R6' if mut=='wrong_radius' and t=='R5' else t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c,width=.3)
 s.text(62,424,'Координаты отверстий',5,False);grid(s,[62,92,116,140,164],432,[('Адрес','X','Y','⌀')]+ROWS,mut)
 s.text(205,424,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(205,436+8*i,t.replace('X=22','X=23') if mut=='wrong_stop' else t,3.5,False)
 if mut=='glyph_collision':s.line((205,434),(265,434),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0413.step',ROOT/'SPURV-0413.pdf')
