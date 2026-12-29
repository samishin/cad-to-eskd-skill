"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
T=lambda p:(140+2*p[0],155-2*p[1])
D=lambda p:(340+2*p[0],155-2*p[1])
G=lambda p:(540+2*p[0],155-2*p[1])
C=lambda p:(730+2*p[0],155-2*p[1])
F=lambda p:(140+2*p[0],320-2*p[1])
F2=lambda p:(340+2*p[0],320-2*p[1])
A=lambda p:(540+2*p[0],320-2*p[1])
B=lambda p:(730+2*p[0],320-2*p[1])
V=lambda p:(140+2*p[0],420-2*p[1])
E=lambda p:(340+2*p[0],420-2*p[1])
MAP=dict(T=T,D=D,G=G,C=C,F=F,F2=F2,A=A,B=B,V=V,E=E)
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
def radial_marks(fn,theta,lab,reverse=False):
 a=math.radians(theta);u=(math.cos(a),math.sin(a))
 # Observer local -Y; in top projection +local Y is up, bottom reverses it.
 direction=(-math.sin(a),math.cos(a))
 d=(direction[0],direction[1] if reverse else -direction[1])
 for k in (-1,1):
  p=(28*k*u[0],28*k*u[1]);p=(p[0],-p[1]) if reverse else p
  o=(k*u[0],k*u[1] if reverse else -k*u[1])
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-16),o,10)
  MARKS.append((tip,d,o,lab,anchor))
radial_marks(T,6,'А');radial_marks(D,-5,'Б',True);radial_marks(D,18,'В',True);radial_marks(T,90,'Е')
for fn,z,r,lab in [(F,1.5,27.575,'Г'),(F2,6,28,'Д')]:
 for x,o in [(-28,(-1,0)),(r,(1,0))]:
  tip=add(fn((x,z)),o,2.5);d=(0,1);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,lab,anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — центр нижнего торца.',
'На виде Л X вправо, Y вверх; на виде Ж Y вниз.',
'Углы от +X против часовой стрелки на виде сверху.',
'Нижний разрыв: Z0...3, углы -12° и 10°.',
'Верхний разрыв: Z3...8, углы 2° и 24°.',
'⌀5: X=-20, Y=0, сквозное.',
'⌀6: X=0, Y=-20, глухое, глубина 3.',
'А–А: 6°; Б–Б: -5°; В–В: 18°; Е–Е: X=0.',
'Г–Г: Z=1,5; Д–Д: Z=6; вынесенные сечения.',
'Размеры со * — справочные.']
LEADS=[(T((-20-2.5/math.sqrt(2),2.5/math.sqrt(2))),(70,117),(42,117),'⌀5'),(T((-3/math.sqrt(2),-20-3/math.sqrt(2))),(118,230),(96,230),'⌀6')]
AXES=[
 ((87,155),(193,155),(T((0,0)),T((-20,0)))),
 ((140,103),(140,207),(T((0,0)),T((0,-20)))),
 ((100,146),(100,164),T((-20,0))),((131,195),(149,195),T((0,-20))),
 ((278,155),(402,155),(D((0,0)),D((-20,0)))),
 ((340,93),(340,217),D((0,0))),((300,146),(300,164),D((-20,0))),
 ((478,155),(602,155),(G((0,0)),G((-20,0)))),
 ((540,93),(540,217),G((0,0))),((500,146),(500,164),G((-20,0))),
 ((668,155),(792,155),(C((0,0)),C((-20,0)))),
 ((730,93),(730,217),(C((0,0)),C((0,-20)))),((690,146),(690,164),C((-20,0))),((721,195),(739,195),C((0,-20))),
 ((140,300),(140,324),(140,312)),((340,300),(340,324),(340,312)),
 ((540,299),(540,324),(540,312)),((730,299),(730,324),(730,312)),
 ((140,399),(140,424),(140,412)),((340,399),(340,424),(340,412)),((300,399),(300,412),(300,407))]
# actual angular dimension arc, reference span only; two independent signed endpoints in table.
ARC=[]
for fn,a,b in [(G,-12,10),(C,2,24)]:
 center=fn((0,0));ARC.append((center,a,b,73))
def arcdim(s,c,a,b,r,mut=None):
 # actual outward radial extensions from outer contour to r+2.
 def p(t,r):
  t=math.radians(t);return(c[0]+r*math.cos(t),c[1]-r*math.sin(t))
 for t in (a,b):s.line(p(t,56),p(t,r+2),.3)
 s.arc(*c,r,a,b-a,.3)
 # tangent arrows point to ends (not radial); paper y down.
 ta=math.radians(a);tb=math.radians(b)
 s.arrow(*p(a,r),-math.sin(-ta),math.cos(ta)) # reverse CCW tangent
 s.arrow(*p(b,r),-math.sin(tb),-math.cos(tb))
 x,y=p((a+b)/2,r+7);s.text(x,y,'22°*' if mut!='wrong_angle' else '20°*',3.5)
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
DAR=((167,322),(0,-1),'Ж',(177,334))
TAR=((120,301),(0,1),'Л',(110,288))
SAR=((203,307),(-1,0),'К',(222,301))
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','F2','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','V','E','G','C'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if n in ('G','C') else g['full'],MAP[n])
 if mut=='false_gap_hatch':hatch(s,[[(14,0),(28,0),(28,8),(14,8),(14,0)]],A)
 if mut=='false_gap_contour':s.line(A((18,0)),A((18,8)),.6)
 for tip,d,o,lab,anchor in MARKS:
  if mut=='old_crossed_marks' and lab=='В':
   tip=(tip[0]-200,310-tip[1]);d=(d[0],-d[1]);o=(o[0],-o[1]);anchor=(anchor[0]-200,310-anchor[1])
  mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in [('А–А',540,340),('Б–Б',730,340),('В–В',140,440),('Е–Е',340,440),('Г–Г',540,235),('Д–Д',730,235),('Ж',340,235),('Л',140,65),('К',340,280)]:s.text(x,y,t,7)
 for aa in (DAR,TAR,SAR):view_arrow(s,*aa)
 s.hd(84,196,280,304,304,'⌀56')
 s.vd(64,404,420,84,84,'8');s.vd(215,414,420,196,196,'3')
 s.hd(312,368,453,420,420,'⌀28')
 # Blind depth from actual floor to mouth, outside part on left; source floor z5.
 s.vd(270,404,410,294,294,'3' if mut!='wrong_depth' else '4')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for c,a,b,r in ARC:arcdim(s,c,a,b,r,mut)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c if isinstance(c[0],tuple) else (c,),width=.3)
 s.text(480,385,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(480,398+9*i,t if mut!='wrong_address' or i!=3 else t.replace('-12','-11'),3.5,False)
 if mut=='glyph_collision':s.line((480,382),(540,382),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0400.step',ROOT/'SPURV-0400.pdf')
