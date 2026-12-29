"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(145+5*p[0],320-5*p[1])
S0=lambda p:(350+5*p[0],320-5*p[1])
A=lambda p:(540+5*p[0],320-5*p[1])
B=lambda p:(735+5*p[0],320-5*p[1])
D=lambda p:(180+5*p[0],460-5*p[1])
C=lambda p:(470+5*p[0],445-5*p[1])
MAP=dict(F=F,S=S0,A=A,B=B,D=D,C=C)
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
for fn,d,lab in [(S0,(-1,0),'А'),(F,(1,0),'Б')]:
 for z,o in [(56,(0,-1)),(0,(0,1))]:
  tip=add(fn((0,z)),o,2.5);anchor=add(add(tip,d,-16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
for x,o in [(-11,(-1,0)),(11,(1,0))]:
 tip=add(F((x,36)),o,2.5);d=(0,1);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'В',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало оси Z — нижний торец головки.',
'Прорезь симметрична; от оси Ø10 до торца.',
'Глухое Ø6: центр X=8, Y=0, ось Z.',
'А–А: X=0; Б–Б: Y=0; В–В: Z=36.',
'Головка — правильный шестиугольник.',
'На виде Г ось X направлена вправо, Y вниз.']
LEADS=[(A((-4,31)),(470,202.5),(445,202.5),'⌀10'),(D((8+3/math.sqrt(2),-3/math.sqrt(2))),(257,495),(285,495),'⌀6')]
AXES=[((115,150),(175,150),(145,150)),(F((0,25)),F((0,54)),F((0,34))), (S0((0,2)),S0((0,54)),S0((0,34))), (A((0,25)),A((0,57)),A((0,34))), (B((0,-1)),B((0,57)),B((0,34))),
 ((510,150),(570,150),(540,150)),((76,460),(284,460),(D((0,0)),D((8,0)))),((180,370),(180,550),D((0,0))),((220,439),(220,481),D((8,0))),((410,445),(530,445),C((0,0))),((470,382),(470,508),C((0,0)))]
# The F principal and A relief cylinder circles are exactly radial from (0,34).
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','S','D'):outline(s,gs['F'] if mut=='wrong_side' and n=='S' else gs[n],MAP[n])
 for n in ('A','B','C'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if n=='C' else g['full'],MAP[n])
 if mut=='false_rear':outline(s,{'sharp':gs['D']['false_rear'],'silhouette':[]},D)
 if mut=='false_closed':s.line(A((-3,56)),A((3,56)),.6)
 for tip,q,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',540,344),('Б–Б',735,344),('В–В',470,526)]:s.text(x,y,t,7)
 # first angle bottom view under separate sight arrow (not falsely projected aligned).
 tip=(200,322);d=(0,-1);s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(210,331,'Г',7);s.text(180,355,'Г',7)
 s.vd(40,40,320,90,145-5*16.4544826719,'56')
 s.vd(50,280,320,145-5*16.4544826719,145-5*16.4544826719,'8')
 s.hd(485,595,15,40,40,'⌀22')
 s.hd(525,555,25,40,40,'6')
 s.vd(240,150,320,175,145+5*16.4544826719,'34' if mut!='wrong_root_z' else '35')
 s.line((775,300),(775,320),.3);s.line((790,320),(773,320),.3);s.arrow(775,300,0,-1);s.arrow(775,320,0,1);s.dtext(773.2,310,'4' if mut!='wrong_depth' else '5',True)
 s.hd(85,275,565,460,460,'38')

 
 # V–V true cross section station address shown by cut marks and notes, not a second conflicting depth.
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c if isinstance(c[0],tuple) else (c,),width=.3)
 s.text(652,392,'Геометрические адреса',5,False)
 if mut=='glyph_collision':s.line((652,389),(710,389),.6)
 for i,t in enumerate(TABLE):s.text(652,404+8*i,t if mut!='wrong_address' or i!=2 else t.replace('8','9'),3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='5:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0394.step',ROOT/'SPURV-0394.pdf')
