"""Actual civil educational one-sheet, no assigned manufacturing requirements."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(100+2*p[0],142-2*p[1])
T=lambda p:(100+2*p[0],330-2*p[1])
L=lambda p:(510+2*p[0],142-2*p[1])
A=lambda p:(390+2*p[0],330-2*p[1])
B=lambda p:(620+2*p[0],330-2*p[1])
V=lambda p:(250+2*p[0],475-2*p[1])
G=lambda p:(470+2*p[0],475-2*p[1])
MAP=dict(F=F,T=T,L=L,A=A,B=B,V=V,G=G)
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
for z,lab in [(8.5,'А'),(30,'Б')]:
 for x,o in [(100,(-1,0)),(300,(1,0))]:
  p=F((0,z));tip=add((x,p[1]),o,2.5);d=(0,1);anchor=add(add(tip,d,-9 if lab=='Б' else -16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
for x,lab in [(66,'В'),(20,'Г')]:
 for y,o in [(70,(0,-1)),(0,(0,1))]:
  tip=add(T((x,y)),o,2.5);d=(1,0);anchor=add(add(tip,d,-16),o,9)
  MARKS.append((tip,d,o,lab,anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
LEADS=[(T((20+5/math.sqrt(2),45+5/math.sqrt(2))),(173,213),(194,213),'⌀10')]
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — нижний передний левый угол.',
'Окно A: z = 5..12; границы Y при X=0: 12 и 24;',
'при X=100: 22 и 34 (прямолинейные стены).',
'Окно B: z = 26..34; границы X при Y=0: 63 и 80;',
'при Y=70: 52,5 и 73 (прямолинейные стены).',
'C: центр X=20, Y=45; плоское дно.',
'А–А: Z=8,5; Б–Б: Z=30.',
'В–В: X=66; Г–Г: X=20.',
'A и B раздельны по высоте.']
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','L'):outline(s,gs[n],MAP[n])
 for n in ('A','B','V','G'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else g['full'],MAP[n])
 for tip,q,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in q) if mut=='reverse_A' and lab=='А' else q,o,lab,anchor,mut)
 for t,x,y in [('А–А',490,177),('Б–Б',720,177),('В–В',180,376),('Г–Г',400,376)]:s.text(x,y,t,7)
 # Overall nominal dimensions, independent source.
 s.hd(100,300,42,62,62,'100')
 s.vd(75,62,142,100,100,'40')
 s.vd(75,190,330,100,100,'70')
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 draw_center(s,(127,240),(153,240),anchors=((140,240),),width=.3)
 draw_center(s,(140,227),(140,253),anchors=((140,240),),width=.3)
 # C blind floor z34, depth 6; G uses screen x380 for actual center y45.
 draw_center(s,(380,390),(380,418),anchors=((380,402),),width=.3)
 s.vd(485,395,407,470,390,'6' if mut!='wrong_depth' else '7')
 s.text(530,388,'Координаты открытых окон и отверстия',5,False)
 for i,t in enumerate(TABLE):s.text(530,400+9*i,t if mut!='wrong_mouth' or i!=4 else t.replace('52,5','53,5'),3.5,False)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision=R['revision'],mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0381.step',ROOT/'SPURV-0381.pdf')
