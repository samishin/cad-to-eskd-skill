"""Linked true local component drawings, fixed authorized educational identities."""
from pathlib import Path
import math,hashlib
from functools import lru_cache
from geometry import ROOT,R,read_part,part_views
from drawing import outline,hatch,mark
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@lru_cache(maxsize=6)
def actual(path,digest,k):return part_views(read_part(path),k)
def tr(origin,k):return lambda p:(origin[0]+k*p[0],origin[1]-k*p[1])
P1MAP={'T':tr((80,320),2),'A':tr((80,125),2)}
P2MAP={'T':tr((100,300),2),'A':tr((90,125),2),'B':tr((320,125),2)}
MAP={'P1':P1MAP,'P2':P2MAP}
MARKS={'P1':[((96,164),(-1,0),(0,-1),'А',(112,159)),((96,336),(-1,0),(0,1),'А',(112,347))],
'P2':[((160,176),(-1,0),(0,-1),'А',(176,171)),((160,284),(-1,0),(0,1),'А',(176,295)),((84,230),(0,-1),(-1,0),'Б',(72,242)),((226,230),(0,-1),(1,0),'Б',(238,242))]}
LABELS={'P1':[('А–А',(195,37))],'P2':[('А–А',(115,38)),('Б–Б',(375,62))]}
NOTES=['1. Материал, допуски, шероховатость','    и технологические данные не заданы.','2. Учебная деталировка. Не для производства.']
P1DATA=['Ось седла — X, координаты Y=35, Z=30.','Отверстие сквозное, центр X=8, Y=8.','X, Y от левого переднего угла основания;','Z от плоскости низа.']
P2DATA=['Ось цилиндра — X; Y=35, Z=30.','Плоскость верха Z=24.','Отверстие глухое; центр X=30, Y=35.','Локальный X от левого торца; Y/Z от угла','основания сборки.']
P1LEAD=(P1MAP['T']((8+3/math.sqrt(2),8+3/math.sqrt(2))),(122,303),(150,303),'⌀6')
P2LEAD=(P2MAP['T']((30+4,35)),(200,210),(240,210),'⌀8')
RADS={
'P1':(P1MAP['A']((45,30-20*math.cos(math.radians(30)))),P1MAP['A']((35,30)),(140,65-10*math.sqrt(3)),(110,65-10*math.sqrt(3))),
'P2':(P2MAP['A']((35-20/math.sqrt(2),30-20/math.sqrt(2))),P2MAP['A']((35,30)),(160+10*math.sqrt(2),65-10*math.sqrt(2)),(205,65-10*math.sqrt(2)))}
CROSSES={'P1':[(P1MAP['T']((8,8)),9,False),(P1MAP['A']((35,30)),8,False)],'P2':[(P2MAP['T']((30,35)),11,False),(P2MAP['A']((35,30)),8,False)]}
AXES={'P1':[((96,81),(96,129),()),((76,250),(284,250),())],'P2':[((160,73),(160,89),()),((380,73),(380,89),()),((96,230),(214,230),((160,230),))]}
def rad(s,tip,center,bend,end,label):
 assert abs((tip[0]-center[0])*(bend[1]-center[1])-(tip[1]-center[1])*(bend[0]-center[0]))<1e-6
 s.line(tip,bend,.3);s.line(bend,end,.3)
 dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
 s.text((bend[0]+end[0])/2,bend[1]-1.5,label,3.5)
def render_part(step,pdf,k,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));r=R['definitions'][k];s.c.setTitle(r['designation']+' — '+r['name']);s.rect(20,5,589,415,.6)
 m=MAP[k];v=view_data or actual(str(Path(step).resolve()),sha(step),k)
 outline(s,v['T'],m['T'])
 for j,(g,sec) in [(j,v[j]) for j in ('A','B') if j in v]:
  for z in sec.values():
   if mut!='missing_hatch':hatch(s,z,m[j],1)
  if mut=='section_only': 
   for z in sec.values():outline(s,z,m[j],('section',))
  else:outline(s,g,m[j])
 for tx,xy in LABELS[k]:s.text(*xy,tx if mut!='wrong_label' else 'Г–Г',7)
 for tip,d,o,lab,anchor in MARKS[k]:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' else d,o,lab,anchor,mut)
 if mut!='missing_axes':
  for (x,y),r0,small in CROSSES[k]:
   if k!='P2' or (x,y)!=P2MAP['T']((30,35)):draw_center(s,(x-r0,y),(x+r0,y),anchors=((x,y),),solid=small,width=.3)
   draw_center(s,(x,y-r0),(x,y+r0),anchors=((x,y),),solid=small,width=.3)
  for a,b,anchors in AXES[k]:draw_center(s,a,b,anchors=anchors,width=.3)
 rad(s,*RADS[k],'R20' if mut!='wrong_radius' else 'R21')
 if k=='P1':
  s.leader(*P1LEAD[:-1],P1LEAD[-1] if mut!='wrong_dia' else '⌀7')
  s.hd(80,280,358,320,320,'100' if mut!='wrong_length' else '101');s.vd(40,180,320,80,80,'70');s.vd(245,85,125,220,220,'20')
  for i,t in enumerate(P1DATA):s.text(355,202+8*i,t if mut!='wrong_address' or i!=1 else 'Отверстие сквозное, центр X=9, Y=8.',3.5,False)
 else:
  s.leader(*P2LEAD[:-1],P2LEAD[-1] if mut!='wrong_dia' else '⌀9')
  Y=300-2*(35-math.sqrt(400-36));s.hd(100,210,315,Y,Y,'55' if mut!='wrong_length' else '56')
  s.vd(448,77,85,388,388,'4' if mut!='wrong_depth' else '5')
  for i,t in enumerate(P2DATA):s.text(355,202+8*i,t if mut!='wrong_address' or i!=2 else 'Отверстие глухое; центр X=31, Y=35.',3.5,False)
 for i,t in enumerate(NOTES):s.text(405,325+8*i,t,3.5,False)
 form1(s,designation=r['designation'],name=r['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':
 for k in ('P1','P2'):render_part(ROOT/(k+'.step'),ROOT/(k+'.pdf'),k)
