"""Actual one-sheet 0367: full sections, explicit independent nominals, no process authority."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(115+p[0],140-p[1])
T=lambda p:(115+p[0],320-p[1])
L=lambda p:(380+p[0],140-p[1])
A=lambda p:(650+2*p[0],145-2*p[1])
B=lambda p:(430+2*p[0],300-2*p[1])
C=lambda p:(650+2*p[0],460-2*p[1])
MAP=dict(F=F,T=T,L=L,A=A,B=B,C=C)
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
MARKS=[((99,298),(0,1),(-1,0),'А',(89,288)),((241,298),(0,1),(1,0),'А',(251,288)),((199,224),(-1,0),(0,-1),'Б',(222,218)),((199,336),(-1,0),(0,1),'Б',(212,345)),((99,262),(0,1),(-1,0),'В',(89,252)),((241,262),(0,1),(1,0),'В',(251,252))]
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# Nominal openings addressed to actual cylinder walls in true axial cuts.
LEADS=[('P1',A((-55,19)),(560,65),(590,65),'⌀12'),('P1L',A((-5,23)),(690,91),(730,91),'⌀20'),('P1R',A((-106,21)),(400,82),(375,82),'⌀16'),
('P2',B((40,46)),(490,184),(530,184),'⌀10'),('P2F',B((5,50)),(408,180),(375,180),'⌀18'),('P2R',B((75,48)),(614,184),(650,184),'⌀14'),
('P3',B((59.5,31)),(630,232),(667,232),'⌀9'),('P4',C((-38,26)),(548,379),(520,379),'⌀8'),('P4T',C((-27,30)),(620,375),(650,375),'⌀14')]
# Address table binds independent center and axial lengths, not derived floors.
COLS=(40,92,155,221,282,360)
ROWS=[('Адрес','Ось','X центра','Y центра','Z центра / глубина'),('P1','X','—','22','13'),('P1L','X','—','22','10 от левого торца'),('P1R','X','—','22','7 от правого торца'),('P2','Y','84','—','41'),('P2F','Y','84','—','11 от переднего торца'),('P2R','Y','84','—','9 от заднего торца'),('P3','Z','84','55','28 от верха'),('P4','Z','34','58','9 от верха'),('P4T','Z','34','58','4 от верха')]
NOTES=['1. Материал, масса, допуски, шероховатость','    и технология не заданы.','2. P1 и P2 не сообщаются; P3 — с P2.','    P4 имеет отдельную глухую полость.','3. Учебная КД. Не для производства.']
CROSSES=[(F((84,41)),12,False),(L((-22,13)),13,False),(T((34,58)),10,False),(T((84,55)),7.5,True),(A((-84,41)),13,False),(B((22,13)),15,False),(C((-84,41)),13,False)]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','T','L'):outline(s,gs[n],MAP[n])
 for n in ('A','B','C'):
  g=gs['A'] if mut=='wrong_B_plane' and n=='B' else gs[n];fn=(lambda p:(430+3*p[0],300-3*p[1])) if mut=='wrong_B_scale' and n=='B' else MAP[n]
  if mut!='no_hatch':hatch(s,g,fn)
  if mut=='B_section_only' and n=='B':outline(s,g,fn,('section',))
  else:outline(s,g['full'],fn)
 for n,p,tx in [('A',(540,25),'А–А (2:1)'),('B',(510,168),'Б–Б (2:1)'),('C',(540,333),'В–В (2:1)')]:s.text(*p,tx if mut!='wrong_label' or n!='B' else 'А–А (2:1)',7)
 for tip,d,o,lab,anchor in MARKS:mark(s,tuple(tip),tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 s.hd(115,225,158,140,140,'110' if mut!='wrong_length' else '111')
 s.hd(115,177,73,108,88,'62');s.hd(115,211,60,108,88,'96')
 s.vd(95,108,140,115,115,'32');s.vd(250,88,140,211,225,'52');s.vd(265,94,140,225,225,'46')
 s.vd(75,240,320,115,115,'80')
 # Explicit center lines in axial openings, all actual geometry.
 for a,b in [(A((2,13)),A((-112,13))),(B((-2,41)),B((82,41))),(B((55,54)),B((55,22))),(C((-34,34)),C((-34,21)))]:draw_center(s,a,b,width=.3)
 if mut!='missing_crosses':
  for center,radius,small in CROSSES:
   x,y=center
   draw_center(s,(x-radius,y),(x+radius,y),anchors=(center,),solid=small,width=.3)
   draw_center(s,(x,y-radius),(x,y+radius),anchors=(center,),solid=small,width=.3)
 for i,(ident,a,b,c,lab) in enumerate(LEADS):
  s.leader(a,b,c,ident+' '+('⌀99' if mut==f'wrong_dia{i}' else lab))
 s.text(40,375,'Координаты центров и глубины, мм',5,False)
 for x in COLS:s.line((x,383),(x,493),.3)
 for i in range(11):s.line((40,383+i*11),(360,383+i*11),.3)
 for i,row in enumerate(ROWS):
  for j,txt in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,391+i*11,'99' if mut=='wrong_table' and (i,j)==(7,3) else txt,3.5)
 s.text(40,506,'X вправо, Y вглубь, Z вверх от левого переднего нижнего угла.',3.5,False)
 for i,tx in enumerate(NOTES):s.text(652,488+7*i,tx,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='1:1',page_format='А1',revision='01',mass_display='',name_size=2.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0367.step',ROOT/'SPURV-0367.pdf')
