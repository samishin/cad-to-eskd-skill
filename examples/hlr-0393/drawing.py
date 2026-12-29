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
T=lambda p:(100+2*p[0],325-2*p[1])
RMAP=lambda p:(370+2*p[0],130-2*p[1])
D=lambda p:(570+2*p[0],70-2*p[1])
A=lambda p:(355+2*p[0],300-2*p[1])
B=lambda p:(575+2*p[0],330-2*p[1])
V=lambda p:(100+2*p[0],455-2*p[1])
MAP=dict(F=F,T=T,R=RMAP,D=D,A=A,B=B,V=V)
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
for y,lab in [(18,'А'),(15,'В')]:
 for x,o in [(100,(-1,0)),(220,(1,0))]:
  # Two close parallel traces separated horizontally for readable terminal arrows.
  tip=add(T((0,y)),(0,0),0);tip=add((x,tip[1]),o,2.5 if lab=='А' else 17.5);d=(0,-1);anchor=add(add(tip,d,-16),o,9)
  if lab=='А':anchor=add(add(tip,d,8),o,9)
  MARKS.append((tip,d,o,lab,anchor))
for x,o in [(100,(-1,0)),(244.2,(1,0))]:
 tip=add((x,110),o,2.5);d=(0,1);anchor=add(add(tip,d,-9),o,9);MARKS.append((tip,d,o,'Б',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — нижний передний левый угол.',
'T: центр X=18, Y=18; ось Z. Нижняя плоскость Z=20.',
'Торец T: при X=8, Z=30; при X=28, Z=34.',
'S: центр Y=35, Z=10; ось X. Начало X=60.',
'Торец S: при Y=28, X=67,9; при Y=42, X=72,1.',
'Оба торца плоские; размеры диаметров относятся к цилиндрам.',
'B: нижнее глухое отверстие; центр X=45, Y=15.',
'А–А: Y=18; Б–Б: Z=10; В–В: Y=15.']
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
LEADS=[(T((18+10/math.sqrt(2),18+10/math.sqrt(2))),(164,248),(186,248),'⌀20'),
(RMAP((35-7/math.sqrt(2),10+7/math.sqrt(2))),(415,100),(392,100),'⌀14'),
(D((45-4/math.sqrt(2),-(15-4/math.sqrt(2)))),(630,83),(610,83),'⌀8')]
AXES=[]
for fn,u,v,r in [(T,18,18,10),(RMAP,35,10,7),(D,45,-15,4)]:
 c=fn((u,v));AXES.extend([((c[0]-2*r-4,c[1]),(c[0]+2*r+4,c[1]),c),((c[0],c[1]-2*r-4),(c[0],c[1]+2*r+4),c)])
AXES.extend([((391,229),(391,264),(391,248)),((692,260),(723,260),(705,260)),((190,438),(190,459),(190,449))])
CIRCLES={'T':((18,18),10),'R':((35,10),7),'D':((45,-15),4)}
def projected_circle(g,n):
 center,r=CIRCLES[n]
 rows=[row for row in g['sharp'] if len(row)>20 and math.dist(row[0],row[-1])<.001 and max(abs(min(p[i] for p in row)-(center[i]-r)) for i in (0,1))<.35 and max(abs(max(p[i] for p in row)-(center[i]+r)) for i in (0,1))<.35]
 assert len(rows)==1 and max(abs(math.dist(v,center)-r) for v in rows[0])<.35
 return rows[0]
def analytical_circles(step):
 s=read_model(step);got={}
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  c=f._geomAdaptor().Cylinder();loc=c.Location().Coord();axis=c.Axis().Direction().Coord();r=c.Radius()
  if abs(axis[0])>.999:got['R']=((loc[1],loc[2]),r)
  elif abs(axis[2])>.999 and f.BoundingBox().zmin>19:got['T']=(loc[:2],r)
  elif abs(axis[2])>.999 and f.BoundingBox().zmax<7:got['D']=((loc[0],-loc[1]),r)
 assert set(got)==set(CIRCLES)
 for k,(center,r) in got.items():assert math.dist(center,CIRCLES[k][0])<1e-6 and abs(r-CIRCLES[k][1])<1e-6
 return got
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step));cc=analytical_circles(step)
 for n in ('F','T','R','D'):
  g=gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n]
  if n in CIRCLES and mut!='faceted_projection' and not (mut=='wrong_bottom' and n=='D'):
   row=projected_circle(g,n);g0=dict(g);g0['sharp']=[q for q in g['sharp'] if q is not row];outline(s,g0,MAP[n])
   center,r=cc[n];s.circle(*MAP[n](center),2*r,.60)
  else:outline(s,g,MAP[n])
 for n in ('A','B','V'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,q,o,lab,anchor in MARKS:
  if mut=='crowded_label_A' and lab=='А':anchor=add(add(tip,q,-7),o,9)
  mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',415,214),('Б–Б',645,214),('В–В',160,365),('Д',420,48),('Е',630,48)]:s.text(x,y,t,7)
 view_arrow(s,(275,110),(-1,0),'Д',(288,98));view_arrow(s,(210,167),(0,-1),'Е',(193,177))
 s.hd(100,220,150,130,130,'60')
 s.vd(67,90,130,100,100,'20')
 s.vd(67,225,325,100,100,'50')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=(c,),width=.3)
 s.vd(196.5,443,455,198,198,'6' if mut!='wrong_depth' else '7')
 s.text(400,464,'Координаты выступов и отверстия',5,False)
 for i,t in enumerate(TABLE):s.text(400,477+8*i,t if mut!='wrong_T' or i!=2 else t.replace('34','35'),3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0393.step',ROOT/'SPURV-0393.pdf')
