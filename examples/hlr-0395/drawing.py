"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(145+2*p[0],160-2*p[1])
T=lambda p:(145+2*p[0],330-2*p[1])
D=lambda p:(390+2*p[0],330-2*p[1])
N=lambda p:(650+2*p[0],330-2*p[1])
A=lambda p:(390+2*p[0],160-2*p[1])
B=lambda p:(650+2*p[0],160-2*p[1])
MAP=dict(F=F,T=T,D=D,N=N,A=A,B=B)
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
for x,o in [(-40,(-1,0)),(40,(1,0))]:
 tip=add(T((x,0)),o,2.5);d=(0,-1);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'А',anchor))
for y,o in [(math.sqrt(1600-9),(0,-1)),(-math.sqrt(1600-9),(0,1))]:
 tip=add(T((3,y)),o,2.5);d=(-1,0);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'Б',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — центр нижнего торца.',
'На виде сверху X вправо, Y вверх; на виде Д Y вниз.',
'Верхний фланец: центр X=3, Y=0, торец Z=36+X/5.',
'Нижний фланец и шейка соосны отверстию ⌀28.',
'А–А: Y=0; Б–Б: X=3.',
'Г — местный дополнительный вид наклонного торца.',
'На виде Г оси отверстий не нормальны плоскости.',
'Все P — сквозные в верхнем фланце, Q — в нижнем.']
ROWS=[('P1','3','30','5'),('P2','3','-30','6'),('P3','32','0','7'),('Q1','-30','0','6'),('Q2','0','30','8')]
LEADS=[
 (T((3-36/math.sqrt(2),36/math.sqrt(2))),(83,260),(54,260),'⌀72'),
 (T((3+2.5/math.sqrt(2),30+2.5/math.sqrt(2))),(177,245),(194,245),'P1'),
 (T((3+3/math.sqrt(2),-30-3/math.sqrt(2))),(180,412),(198,412),'P2'),
 (T((32+3.5/math.sqrt(2),3.5/math.sqrt(2))),(242,295),(258,295),'P3'),
 (D((-30-3/math.sqrt(2),3/math.sqrt(2))),(294,277),(311,277),'Q1'),
 (D((4/math.sqrt(2),-30-4/math.sqrt(2))),(430,414),(449,414),'Q2'),
 (F((10,38)),(195,40),(225,40),'1:5')]
AXES=[
 ((145,72),(145,113),(145,100)),((145,122),(145,166),(145,145)),
 ((390,76),(390,167),(390,100)),
 ((650,80),(650,166),(650,105)),
 ((73,330),(218,330),(T((0,0)),T((3,0)),T((32,0)))),
 ((145,247),(145,414),T((0,0))),
 ((151,255),(151,405),(T((3,0)),T((3,30)),T((3,-30)))),
 ((390-84,330),(390+84,330),(D((0,0)),D((-30,0)))),
 ((390,246),(390,414),(D((0,0)),D((0,-30)))),
 ((151-9,270),(151+9,270),T((3,30))),
 ((151-10,390),(151+10,390),T((3,-30))),
 ((209,321),(209,339),T((32,0))),
 ((330,321),(330,339),D((-30,0))),
 ((379,390),(401,390),D((0,-30))),
]
for xx,yy,r in [(3,0,36),(0,0,14),(3,30,2.5),(3,-30,3),(32,0,3.5)]:
 c=N((math.sqrt(1.04)*xx+7.2/math.sqrt(1.04),yy))
 if xx==3 and yy==0:
  AXES.append(((c[0],c[1]-76),(c[0],c[1]+76),(N((math.sqrt(1.04)*3+7.2/math.sqrt(1.04),30)),c,N((math.sqrt(1.04)*3+7.2/math.sqrt(1.04),-30)))))
  AXES.append(((c[0]-78,c[1]),(c[0]+78,c[1]),(N((7.2/math.sqrt(1.04),0)),c,N((math.sqrt(1.04)*32+7.2/math.sqrt(1.04),0)))))
 elif xx==0 and yy==0:AXES.append(((c[0],c[1]-32),(c[0],c[1]+32),c))
 elif xx==32:AXES.append(((c[0],c[1]-11),(c[0],c[1]+11),c))
 else:AXES.append(((c[0]-2*r-4,c[1]),(c[0]+2*r+4,c[1]),c))
AXES.extend([((330,140),(330,164),(330,153)),((454,68),(454,108),(454,88)),((590,82),(590,108),(590,96)),((710,82),(710,108),(710,96)),((710,140),(710,164),(710,153))])
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# Top face normal N direction towards object in front projection.
NA=(.2/math.sqrt(1.04),1/math.sqrt(1.04))
NAR=((165,80),NA,'Г',(151,55))
DAR=((190,162),(0,-1),'Д',(202,175))
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','D','N'):
  g=gs[n]
  if n=='T' and mut=='old_projection':g={'sharp':gs['T']['old_top_loops']+gs['T']['sharp'][5:],'silhouette':gs['T']['silhouette']}
  if n=='N' and mut=='false_circle':g={'sharp':gs['T']['sharp'][:5],'silhouette':[]}
  outline(s,g,MAP[n])
 if mut=='false_rear':outline(s,{'sharp':[gs['T']['hidden_lower_loop']],'silhouette':[]},T)
 for n in ('A','B'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in [('А–А',390,195),('Б–Б',650,195),('Д',390,235),('Г',670,235)]:s.text(x,y,t,7)
 for a,d,t,b in (NAR,DAR):view_arrow(s,a,d,t,b)
 # actual source dimension chains: levels z8 and z28; top z36 at X0 plus 1:5.
 s.hd(65,225,185,160,160,'⌀80')
 s.vd(50,144,160,65,65,'8')
 s.vd(38,104,160,79,65,'28')
 s.line((97,120),(193,120),.3);s.arrow(97,120,-1,0);s.arrow(193,120,1,0);s.dtext(145,118.4,'⌀48')
 s.hd(362,418,180,160,160,'⌀28')
 for a,b,c,t in LEADS[:-1]:s.leader(a,b,c,t)
 a,b,c,t=LEADS[-1];s.line(a,b,.3);s.line(b,c,.3);dx,dy=a[0]-b[0],a[1]-b[1];m=math.hypot(dx,dy);s.arrow(*a,dx/m,dy/m)
 # ГОСТ 2.307-2011 5.42: acute point towards the descending left side.
 z=1 if mut!='wrong_slope_sign' else -1
 s.line((201,38.5),(201+6*z,38.5),.3);s.line((201,38.5),(201+6*z,35.5),.3);s.text(216,38.5,'1:5' if mut!='wrong_slope_value' else '1:4',3.5)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c if isinstance(c[0],tuple) else (c,),width=.3)
 if mut=='old_axis_cross':draw_center(s,(145,72),(145,166),anchors=((145,100),),width=.3)
 s.text(40,444,'Координаты отверстий',5,False)
 x=[40,75,105,135,170];y0=452
 for v in x:s.line((v,y0),(v,y0+48),.3)
 for i in range(7):s.line((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate([('Адрес','X','Y','⌀')]+ROWS):
  for j,t in enumerate(row):
   if mut=='wrong_address' and i==1 and j==1:t='4'
   s.text((x[j]+x[j+1])/2,y0+8*i+6,t,3.5)
 s.text(195,444,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(195,456+9*i,t,3.5,False)
 if mut=='glyph_collision':s.line((195,441),(253,441),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0395.step',ROOT/'SPURV-0395.pdf')
