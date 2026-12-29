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
T=lambda p:(100+2*p[0],300-2*p[1])
D=lambda p:(500+2*p[0],180-2*p[1])
A=lambda p:(160+2*p[0],412-2*p[1])
B=lambda p:(390+2*p[0],412-2*p[1])
V=lambda p:(770+2*p[0],412-2*p[1])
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
th=math.pi/6;u=(math.cos(th),-math.sin(th));dd=(-math.sin(th),-math.cos(th))
for t,oo in [(-25/math.cos(th),tuple(-v for v in u)),(70,u)]:
 tip=add(add(T((25,25)),u,2*t),oo,2.5);anchor=(82,291) if t<0 else add(add(tip,dd,-16),oo,9);MARKS.append((tip,dd,oo,'А',anchor))
for x,o in [(100,(-1,0)),(300,(1,0))]:
 tip=add((x,250),o,2.5);d=(0,-1);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'Б',anchor))
for y,o in [(60,(0,-1)),(0,(0,1))]:
 tip=add(T((55,y)),o,2.5);d=(1,0);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'В',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
LEADS=[
 (T((25-5*math.cos(th)-10*math.sin(th),25-5*math.sin(th)+10*math.cos(th))),(127,209),(111,209),'P'),
 (D((25-3*math.cos(th)-6*math.sin(th),-(25-3*math.sin(th)+6*math.cos(th)))),(525,273),(509,273),'P'),
 (T((70+6/math.sqrt(2),25+6/math.sqrt(2))),(264,219),(286,219),'⌀12'),
 (D((70+10/math.sqrt(2),-(25+10/math.sqrt(2)))),(664,274),(690,274),'⌀20'),
 (T((62+3/math.sqrt(2),50+3/math.sqrt(2))),(235,189),(262,189),'R3 × 4')]
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — нижний передний левый угол.',
'P: центр (25;25), квадрат, угол 30° от +X.',
'Сторона квадрата P при Z=0: 12; при Z=16: 20.',
'Q: центр (70;25), диаметры на видах сверху и Д.',
'C: X=45..65, Y=43..53; углы по выноске.',
'Плоское дно C, глубина указана на В–В.',
'P и Q сквозные, C глухое.',
'А–А по стороне квадрата; Б–Б: Y=25.',
'В–В: X=55.']
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
AXES=[]
for fn,y,r in [(T,25,6),(D,-25,10)]:
 x,y0=fn((70,y));AXES.extend([((x-2*r-4,y0),(x+2*r+4,y0),(x,y0)),((x,y0-2*r-4),(x,y0+2*r+4),(x,y0))])
for fn,cy,extent,sign in [(T,25,24,-1),(D,-25,16,1)]:
 c=fn((25,cy))
 for o in [(math.cos(th),sign*math.sin(th)),(-math.sin(th),sign*math.cos(th))]:
  AXES.append((add(c,o,-extent),add(c,o,extent),c))
AXES.extend([((160,375),(160,417),(160,396)),((440,375),(440,417),(440,396))])
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','V'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,q,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',190,360),('Б–Б',490,360),('В–В',710,360),('Д',600,158)]:s.text(x,y,t,7)
 view_arrow(s,(190,128),(0,-1),'Д',(173,137))
 s.hd(100,300,58,78,78,'100')
 s.vd(75,78,110,100,100,'16')
 s.vd(75,180,300,100,100,'60')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=(c,),width=.3)
 # True cone section axis and blind depth at V, explicit C end.
 draw_center(s,(530,375),(530,417),anchors=((530,396),),width=.3)
 s.vd(788,380,392,770,684,'6' if mut!='wrong_depth' else '7')
 s.text(60,454,'Координаты и размеры проёмов',5,False)
 for i,t in enumerate(TABLE):s.text(60,467+9*i,t if mut!='wrong_P' or i!=2 else t.replace('20','21'),3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision=R['revision'],mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0383.step',ROOT/'SPURV-0383.pdf')
