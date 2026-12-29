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
def tr(origin,k=2):return lambda p:(origin[0]+k*p[0],origin[1]-k*p[1])
MAP={'P1':{'F':tr((90,125)),'T':tr((90,310)),'A':tr((330,125))},'P2':{'F':tr((90,125)),'T':tr((90,310)),'A':tr((280,125)),'E':tr((35,125))}}
MARKS={'P1':[((87.5,270),(0,-1),(-1,0),'А',(75,285)),((187.5,270),(0,-1),(1,0),'А',(200,285))],
'P2':[((172.5,220),(0,-1),(-1,0),'А',(158,235)),((292.5,220),(0,-1),(1,0),'А',(305,235))]}
LABELS={'P1':[('А–А',(380,60))],'P2':[('А–А',(422,60))]}
NOTES=['1. Материал, допуски, шероховатость','    и технологические данные не заданы.','2. Учебная деталировка. Не для производства.']
P1DATA=['Глухое отверстие; центр X=20, Y=20.','X, Y от левого переднего угла детали;','Z от плоскости низа.']
P2DATA=['Глухое отверстие в правом торце.','Центр Y=45, Z=10 от передней и','нижней плоскостей.']
LEADS={'P1':(MAP['P1']['T']((20+4/math.sqrt(2),20+4/math.sqrt(2))),(153,245),(170,245),'⌀8'),
'P2':(MAP['P2']['E']((45-4/math.sqrt(2),10+4/math.sqrt(2))),(108,91),(96,91),'⌀8')}
CROSSES={'P1':[(MAP['P1']['T']((20,20)),12,False)],'P2':[(MAP['P2']['E']((45,10)),12,False)]}
AXES={'P1':[((370,80),(370,101),())],'P2':[((458,105),(484,105),())]}
def render_part(step,pdf,k,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));r=R['definitions'][k];s.c.setTitle(r['designation']+' — '+r['name']);s.rect(20,5,589,415,.6)
 m=MAP[k];v=view_data or actual(str(Path(step).resolve()),sha(step),k)
 for n in ('F','T','E'):
  if n in v:outline(s,v[n],m[n])
 g,sec=v['A']
 for z in sec.values():
  if mut!='missing_hatch':hatch(s,z,m['A'],1)
 if mut=='section_only':
  for z in sec.values():outline(s,z,m['A'],('section',))
 else:outline(s,g,m['A'])
 for tx,xy in LABELS[k]:s.text(*xy,tx if mut!='wrong_label' else 'Г–Г',7)
 for tip,d,o,lab,anchor in MARKS[k]:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' else d,o,lab,anchor,mut)
 if mut!='missing_axes':
  for (x,y),r0,small in CROSSES[k]:
   draw_center(s,(x-r0,y),(x+r0,y),anchors=((x,y),),solid=small,width=.3);draw_center(s,(x,y-r0),(x,y+r0),anchors=((x,y),),solid=small,width=.3)
  for a,b,anchors in AXES[k]:draw_center(s,a,b,anchors=anchors,width=.3)
 s.leader(*LEADS[k][:-1],LEADS[k][-1] if mut!='wrong_dia' else '⌀9')
 if k=='P1':
  s.hd(90,185,60,85,85,'47,5' if mut!='wrong_length' else '48,5');s.hd(90,175,145,125,125,'42,5');s.vd(65,85,125,90,90,'20');s.vd(65,190,310,90,90,'60')
  s.vd(440,85,97,425,378,'6' if mut!='wrong_depth' else '7')
  for i,t in enumerate(P1DATA):s.text(330,205+8*i,t if mut!='wrong_address' or i!=0 else 'Глухое отверстие; центр X=21, Y=20.',3.5,False)
 else:
  s.hd(185,290,60,85,85,'52,5' if mut!='wrong_length' else '53,5');s.hd(175,290,145,125,125,'57,5');s.vd(310,85,125,290,290,'20');s.vd(325,190,310,290,290,'60')
  s.hd(460,480,155,113,113,'10' if mut!='wrong_depth' else '11')
  for i,t in enumerate(P2DATA):s.text(350,205+8*i,t if mut!='wrong_address' or i!=1 else 'Центр Y=46, Z=10 от передней и',3.5,False)
 for i,t in enumerate(NOTES):s.text(405,325+8*i,t,3.5,False)
 form1(s,designation=r['designation'],name=r['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':
 for k in ('P1','P2'):render_part(ROOT/(k+'.step'),ROOT/(k+'.pdf'),k)
