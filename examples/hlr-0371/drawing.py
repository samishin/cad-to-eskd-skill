"""Actual one-sheet 0367: full sections, explicit independent nominals, no process authority."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(210+2*p[0],340-2*p[1])
T=lambda p:(210+2*p[0],160-2*p[1])
L=lambda p:(610+2*p[0],160-2*p[1])
A=lambda p:(210+2*p[0],425-2*p[1])
B=lambda p:(610+2*p[0],425-2*p[1])
MAP=dict(F=F,T=T,L=L,A=A,B=B)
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
def hatch(s,g,fn):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
 s.c.restoreState()
def add(p,d,L):return(p[0]+L*d[0],p[1]+L*d[1])

def unit(a):t=math.radians(a);return (math.cos(t),-math.sin(t))
def at(r,a,lower=False):
 t=math.radians(a);return (610+2*r*math.cos(t),160+2*r*math.sin(t)) if lower else (210+2*r*math.cos(t),160-2*r*math.sin(t))
def mark_spec(theta,flip,lab):
 o=unit(theta+180*flip);tip=add((210,160),o,116);d=unit(theta-90)
 # Put label near arrow stem, not crossing cut stroke or disk.
 anchor=add(add(tip,d,-16),o,9)
 return tip,d,o,lab,anchor
MARKS=[mark_spec(80,i,'А') for i in (0,1)]+[mark_spec(222.5,i,'Б') for i in (0,1)]
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)

LEADS=[
 ('P_inner',at(20,50),(331,114),(360,114),'P R20'),('P_outer',at(32,92),(190,78),(162,78),'P R32'),
 ('W_inner',at(22,210),(155,214),(126,214),'W R22'),('W_outer',at(36,240),(185,244),(205,244),'W R36'),
 ('Q_inner',at(26,80,True),(661,212),(690,212),'Q R26'),('Q_outer',at(38,128,True),(532,235),(502,235),'Q R38'),
 ('bore',at(10,-20),(250,187),(281,187),'⌀20')]
ROWS=[('Сектор','Начальный угол','Конечный угол','Сторона'),('P','20°','100°','Верхняя'),('Q','60°','145°','Нижняя'),('W','200°','245°','Сквозное')]
COLS=(50,116,203,290,370)
NOTES=['1. * Размеры для справок.','2. P и Q не сообщаются; W сквозное.','3. Материал, масса, допуски,','    шероховатость и технология не заданы.','4. Учебная КД. Не для производства.']
VIEW_ARROWS=[((150,302),(0,1),'Г',(137,294)),((150,346),(0,-1),'Д',(137,359))]
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-14),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','L'):outline(s,gs['T'] if n=='L' and mut=='wrong_lower' else gs[n],MAP[n])
 for n in ('A','B'):
  g=gs['A'] if n=='B' and mut=='wrong_B_plane' else gs[n];fn=(lambda p:(610+3*p[0],425-3*p[1])) if n=='B' and mut=='wrong_scale' else MAP[n]
  if mut!='missing_hatch':hatch(s,g,fn)
  if mut=='section_only' and n=='A':outline(s,g,fn,('section',))
  else:outline(s,g['full'],fn)
 for label,xy in [('Г',(210,27)),('Д',(610,27)),('А–А',(210,382)),('Б–Б',(610,382))]:s.text(*xy,label if mut!='wrong_label' or label!='Б–Б' else 'А–А',7)
 for m in MARKS:
  tip,d,o,lab,anchor=m;mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for tip,d,lab,anchor in VIEW_ARROWS:view_arrow(s,tip,tuple(-v for v in d) if mut=='wrong_view_arrow' else d,lab,anchor)
 if mut!='missing_axes':
  for x,y in [(210,160),(610,160)]:
   draw_center(s,(x-105,y),(x+105,y),anchors=((x,y),),width=.3);draw_center(s,(x,y-105),(x,y+105),anchors=((x,y),),width=.3)
  for a,b,anchors in [((210,304),(210,344),()),((210,388),(210,429),()),((610,388),(610,429),())]:draw_center(s,a,b,anchors=anchors,width=.3)
 s.text(326,158,'+X',3.5);s.text(726,158,'+X',3.5)
 s.vd(95,60,260,210,210,'⌀100' if mut!='wrong_dia' else '⌀101')
 s.hd(210,302,358,340,340,'46');s.vd(322,308,340,302,302,'16')
 # True thicknesses in A-A: upper P from z11..16, lower Q from z0..7.
 # At radial az80, upper P left span x146..170, Q left x134..158.
 s.vd(158,393,403,146,146,'5');s.vd(145,411,425,134,134,'7')
 # Derived web thickness intentionally not a third controlling dimension.
 s.vd(95,403,411,146,158,'4*' if mut!='wrong_web' else '5*')
 for i,(ident,a,b,c,lab) in enumerate(LEADS):
  if mut=='old_W_leader' and ident=='W_outer':b,c=(120,248),(90,248)
  s.leader(a,b,c,lab if mut!=f'wrong_radius{i}' else 'R99')
 s.text(50,452,'Угловые координаты границ секторов',5,False)
 for x in COLS:s.line((x,460),(x,504),.3)
 for i in range(5):s.line((50,460+11*i),(370,460+11*i),.3)
 for i,row in enumerate(ROWS):
  for j,tx in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,468+11*i,'65°' if mut=='wrong_angle' and (i,j)==(2,1) else tx,3.5)
 s.text(50,517,'Углы от +X против часовой стрелки при взгляде Г.',3.5,False)
 s.text(50,525,'На виде Д координаты Y зеркальны относительно X.',3.5,False)
 for i,tx in enumerate(NOTES):s.text(652,488+7*i,tx,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0371.step',ROOT/'SPURV-0371.pdf')
