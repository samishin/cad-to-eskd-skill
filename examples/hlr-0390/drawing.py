"""Actual civil educational one-sheet, no assigned manufacturing requirements."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(100+2*p[0],120-2*p[1])
T=lambda p:(100+2*p[0],330-2*p[1])
D=lambda p:(390+2*p[0],210-2*p[1])
A=lambda p:(390+2*p[0],420-2*p[1])
B=lambda p:(100+2*p[0],475-2*p[1])
V=lambda p:(650+2*p[0],420-2*p[1])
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
for y,lab in [(20,'А'),(40,'Б')]:
 for x,o in [(100,(-1,0)),(260,(1,0))]:
  tip=add((x,330-2*y),o,2.5);d=(0,-1);anchor=add(add(tip,d,-16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
for y,o in [(60,(0,-1)),(0,(0,1))]:
 tip=add(T((65,y)),o,2.5);d=(-1,0);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'В',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — левый передний нижний угол плиты.',
'T: центр X=20, Y=20; A — соосное глухое.',
'B: центр X=65, Y=40; C: центр X=67, Y=40.',
'H: центр X=40, Y=40, сквозное.',
'Торцы T, B и дно A, C плоские.',
'А–А: Y=20; Б–Б: Y=40; В–В: X=65.',
'В–В касается C, но не рассекает его полость.']
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# Axial projections of true conical rims and actual circular holes.
LEADS=[(T((20-12/math.sqrt(2),20+12/math.sqrt(2))),(110,260),(125,260),'⌀24'),
(T((20+7/math.sqrt(2),20+7/math.sqrt(2))),(161,266),(177,266),'⌀14'),
(T((20+3/math.sqrt(2),20-3/math.sqrt(2))),(164,309),(179,309),'⌀6'),
(T((40+4/math.sqrt(2),40+4/math.sqrt(2))),(200,230),(218,230),'⌀8'),
(D((65+10/math.sqrt(2),-(40+10/math.sqrt(2)))),(546,313),(568,313),'⌀20'),
(D((65-6/math.sqrt(2),-(40+6/math.sqrt(2)))),(494,317),(474,317),'⌀12'),
(D((67+2/math.sqrt(2),-(40-2/math.sqrt(2)))),(551,282),(567,282),'⌀4')]
AXES=[]
# Two concentric top/bottom boss centers. Lower eccentric hole center has separate vertical axis;
# shared horizontal axis Y=40 through both actual centers.
for fn,x,y,r in [(T,20,20,12),(T,40,40,4),(D,40,-40,4)]:
 c=fn((x,y));AXES.extend([((c[0]-2*r-4,c[1]),(c[0]+2*r+4,c[1]),(c[0],c[1])),((c[0],c[1]-2*r-4),(c[0],c[1]+2*r+4),(c[0],c[1]))])
c=D((65,-40));e=D((67,-40))
AXES.extend([((c[0]-24,c[1]),(c[0]+24,c[1]),(c,e)),((c[0],c[1]-24),(c[0],c[1]+24),c),((e[0],e[1]-8),(e[0],e[1]+8),e),((430,367),(430,424),(430,400)),((230,468),(230,507),(230,475)),((234,485),(234,503),(234,495)),((730,412),(730,449),(730,432))])
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','V'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
  if n=='V' and mut=='false_tangent':s.line(V((40,-12)),V((40,-7)),.6)
 for tip,q,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',470,350),('Б–Б',180,410),('В–В',710,350),('Д',470,190)]:s.text(x,y,t,7)
 view_arrow(s,(180,163),(0,-1),'Д',(163,174))
 s.hd(100,260,55,104,104,'80');s.vd(67,104,120,100,100,'8');s.vd(67,210,330,100,100,'60')
 # Distinct protrusion heights; independent source axial dimensions.
 s.vd(75,72,104,140,116,'16');s.vd(285,120,144,250,242,'12')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c if isinstance(c[0],tuple) else (c,),width=.3)
 s.vd(565,372,384,436,436,'6' if mut!='wrong_depth_A' else '7')
 s.vd(290,489,499,238,238,'5' if mut!='wrong_depth_C' else '6')
 s.text(390,474,'Координаты выступов и отверстий',5,False)
 for i,t in enumerate(TABLE):s.text(390,487+8*i,t if mut!='wrong_C' or i!=2 else t.replace('67','66'),3.5,False)
 s.text(390,543,'Разность X центров B и C: 2 (справочно).',3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0390.step',ROOT/'SPURV-0390.pdf')
