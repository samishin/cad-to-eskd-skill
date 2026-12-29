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
A=lambda p:(390+2*p[0],165-2*p[1])
B=lambda p:(650+2*p[0],165-2*p[1])
T=lambda p:(145+2*p[0],305-2*p[1])
D=lambda p:(350+2*p[0],305-2*p[1])
G=lambda p:(550+2*p[0],305-2*p[1])
E=lambda p:(745+2*p[0],305-2*p[1])
C=lambda p:(145+2*p[0],480-2*p[1])
MAP=dict(F=F,A=A,B=B,T=T,D=D,G=G,E=E,C=C)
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
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,lab,anchor))
pair(T,[(-32,0),(32,0)],[(-1,0),(1,0)],(0,-1),'А')
pair(T,[(0,-32),(0,32)],[(0,1),(0,-1)],(-1,0),'Б')
pair(F,[(-32,4),(32,4)],[(-1,0),(1,0)],(0,-1),'В')
pair(F,[(-32,12),(32,12)],[(-1,0),(1,0)],(0,1),'Г')
pair(F,[(-32,22),(32,22)],[(-1,0),(1,0)],(0,1),'Д')
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
LABELS=[('А–А',390,203),('Б–Б',650,197),('В–В',145,561),('Г–Г',550,393),('Д–Д',745,393),('Ж',350,224)]
ROWS=[('О1','22','0','6','Сквозное'),('О2','-23','0','4','Глубина 4')]
TABLE=['Начало X, Y, Z — центр нижнего торца.',
'На виде сверху X вправо, Y вверх; на виде Ж Y вниз.',
'Границы перемычки: X=-3 и X=2; Z=8 и Z=16.',
'Перемычка соединяет стенки центрального отверстия.',
'В средней зоне два раздельных сегмента полости.',
'В обоих крайних зонах центральное отверстие полное.',
'О1, О2 не сообщаются с центральным отверстием.',
'А–А: Y=0; Б–Б: X=0.',
'В–В Z=4; Г–Г Z=12; Д–Д Z=22.',
'Полные разрезы, задние контуры без штриховки.',
'* Размер для справок.']
LEADS=[
 (T((22+3/math.sqrt(2),3/math.sqrt(2))),(220,255),(236,255),'О1'),
 (T((-23-2/math.sqrt(2),2/math.sqrt(2))),(67,260),(50,260),'О2')]
AXES=[]
def axes(fn,extent,holes):
 cx,cy=fn((0,0));anc=[(cx,cy)]+[fn((x,0)) for x,r in holes]
 AXES.append(((cx-extent,cy),(cx+extent,cy),tuple(anc)))
 AXES.append(((cx,cy-extent),(cx,cy+extent),((cx,cy),)))
 for x,r in holes:
  px,py=fn((x,0));AXES.append(((px,py-2*r-3),(px,py+2*r+3),((px,py),)))
axes(T,58,[(22,3),(-23,2)])
axes(D,68,[(22,3)])
axes(C,68,[(22,3)])
axes(G,68,[(22,3)])
axes(E,68,[(22,3),(-23,2)])
for fn in (F,A,B):
 x,y=fn((0,0));AXES.append(((x,y-53),(x,y+5),((x,y-24),)))
for x in (344,434):AXES.append(((x,111 if x==344 else 111),(x,130 if x==344 else 170),((x,121 if x==344 else 141),)))
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
DAR=((165,166),(0,-1),'Ж',(177,185))
def grid(s,x,y0,rows,mut):
 for v in x:s.line((v,y0),(v,y0+8*len(rows)),.3)
 for i in range(len(rows)+1):s.line((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):
   if mut=='wrong_hole_address' and row[0]=='О1' and j==1:t='21'
   s.text((x[j]+x[j+1])/2,y0+8*i+6,t,3.5)
DIMH=[(81,209,82,117,117,'⌀64',False),(366,414,188,165,165,'⌀24',False),(384,394,101,133,133,'5*',True)]
DIMV=[(42,117,165,81,81,'24'),(476,149,165,394,454,'8*'),(489,133,165,394,454,'16*')]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','C','G','E'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(gs['C']['section'] if mut=='wrong_G_hatch' and n=='G' else g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if mut=='no_rear_C' and n=='C' else g['full'],MAP[n])
 if mut=='false_gap_hatch':hatch(s,[[(-2.5,-4),(1.5,-4),(1.5,4),(-2.5,4),(-2.5,-4)]],C)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in LABELS:s.text(x,y,t,7)
 view_arrow(s,*DAR)
 for x0,x1,y,e0,e1,t,short in DIMH:s.hd(x0,x1,y,e0,e1,t,short=short)
 for x,y0,y1,e0,e1,t in DIMV:s.vd(x,y0,y1,e0,e1,t)
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c,width=.3)
 s.text(258,424,'Координаты отверстий',5,False);grid(s,[258,286,310,334,358,408],432,[('Адрес','X','Y','⌀','Вид')]+ROWS,mut)
 s.text(425,424,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(425,436+8*i,t.replace('X=-3','X=-4') if mut=='wrong_septum_address' else t,3.5,False)
 if mut=='glyph_collision':s.line((425,434),(490,434),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0410.step',ROOT/'SPURV-0410.pdf')
