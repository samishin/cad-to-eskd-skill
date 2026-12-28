"""Linked parts derived from actual XCAF; each exact educational identity, not separate corpus count."""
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
P1MAP={'T':tr((80,330),2),'A':tr((320,100),2),'B':tr((320,151),2)}
P2MAP={'T':tr((100,290),5),'A':tr((80,115),5),'B':tr((305,115),5)}
P3MAP={'T':tr((180,250),5),'A':tr((180,125),5)}
MAP={'P1':P1MAP,'P2':P2MAP,'P3':P3MAP}
MARKS={'P1':[((64,254),(0,1),(-1,0),'А',(53,244)),((336,254),(0,1),(1,0),'А',(347,244)),((64,210),(0,1),(-1,0),'Б',(53,200)),((336,210),(0,1),(1,0),'Б',(347,200))],
'P2':[((150,164),(-1,0),(0,-1),'А',(166,159)),((150,306),(-1,0),(0,1),'А',(166,317)),((240,164),(-1,0),(0,-1),'Б',(256,159)),((240,306),(-1,0),(0,1),'Б',(256,317))],
'P3':[((119,250),(0,1),(-1,0),'А',(108,240)),((271,250),(0,1),(1,0),'А',(282,240))]}
LABELS={'P1':[('А–А',(200,59)),('Б–Б',(200,110))],'P2':[('А–А',(135,42)),('Б–Б',(360,42))],'P3':[('А–А',(165,35))]}
NOTES=['1. Материал, допуски, шероховатость','    и технологические данные не заданы.','2. Учебная деталировка. Не для производства.']
P1DATA=['A: контур по последовательным вершинам,','в таблице; глубины на разрезе А-А.','B: центр (86; 38), плоскость X=76;','сохраняемая область X≥76.','Два отверстия сквозные; центры:','(8; 60), (112; 62).','X, Y от левого переднего угла.']
P2DATA=['N1/N2: открытые к Y=0 и верхней грани.','Концы — полуокружности; радиусы на плане.','Дно обеих выборок Z=7 от низа.','X, Y от левого переднего угла.']
P3DATA=['O — центр наружной окружности.','Плоская грань X=-9; область X≥-9.','Отверстие сквозное, центр (3; 0).','X, Y от O; Z от плоскости низа.']
ROWS1=[('A','X, мм','Y, мм'),('1','12','14'),('2','54','14'),('3','54','36'),('4','48','42'),('5','12','42')]
ROWS2=[('Паз','X центра','Y центра'),('N1','10','6'),('N2','28','9')]
COLS1=(375,420,480,570);COLS2=(375,435,500,570)
LEADS={'P1':[(P1MAP['T']((104,38)),(345,230),(365,230),'B R18'),(P1MAP['T']((8,63)),(75,172),(45,172),'2 отв. Ø6')],
'P2':[(P2MAP['T']((10,9)),(132,221),(110,221),'N1 R3'),(P2MAP['T']((28,13)),(305,196),(335,196),'N2 R4')],
'P3':[(P3MAP['T']((15,0)),(271,214),(298,214),'R15'),(P3MAP['T']((8,0)),(275,278),(305,278),'Ø10')]}
CROSSES={'P1':[(P1MAP['T']((8,60)),9,False),(P1MAP['T']((112,62)),9,False),(P1MAP['T']((86,38)),40,False)],
'P2':[(P2MAP['T']((10,6)),19,False),(P2MAP['T']((28,9)),24,False)],
'P3':[(P3MAP['T']((0,0)),80,False),(P3MAP['T']((3,0)),29,False)]}
AXES={'P1':[((304,119),(304,155),())],'P2':[((150,241),(150,294),((150,260),)),((240,221),(240,294),((240,245),))],'P3':[((165,46),(165,129),())]}
def text_table(s,cols,y,rows,h=10):
 for x in cols:s.line((x,y),(x,y+h*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+h*i),(cols[-1],y+h*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+7.5+h*i,t,3.5)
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
 if mut!='missing_crosses':
  for (x,y),r0,small in CROSSES[k]:
   # P3 centers share horizontal ordinate; avoid duplicate axis strokes.
   if k!='P3' or x==180:draw_center(s,(x-r0,y),(x+r0,y),anchors=((x,y),) if k!='P3' else ((180,250),(195,250)),solid=small,width=.3)
   if k!='P2':draw_center(s,(x,y-r0),(x,y+r0),anchors=((x,y),),solid=small,width=.3)
 if mut!='missing_axes' and mut!='missing_crosses':
  for a,b,anchors in AXES[k]:draw_center(s,a,b,anchors=anchors,width=.3)
 for i,(a,b,c,lab) in enumerate(LEADS[k]):
  s.leader(a,b,c,lab if mut!='wrong_dia' or i!=0 else 'R99')
 if k=='P1':
  s.hd(80,320,348,330,330,'120' if mut!='wrong_length' else '121');s.vd(40,178,330,80,80,'76');s.vd(365,72,100,320,320,'14');s.vd(139,72,82,168,168,'5');s.vd(249,72,84,212,212,'6')
  s.text(375,165,'Координаты контура A, мм',5,False);text_table(s,COLS1,173,ROWS1)
  for i,t in enumerate(P1DATA):s.text(375,247+8*i,t if mut!='wrong_address' or i!=2 else 'B: центр (87; 38), R18, плоскость X=76;',3.5,False)
 elif k=='P2':
  s.hd(100,280,328,290,290,'36' if mut!='wrong_length' else '37');s.vd(60,180,290,100,100,'22');s.vd(205,55,115,190,190,'12')
  s.text(375,176,'Координаты выборок, мм',5,False);text_table(s,COLS2,185,ROWS2)
  for i,t in enumerate(P2DATA):s.text(375,229+8*i,t if mut!='wrong_address' or i!=2 else 'Дно обеих выборок Z=6 от низа.',3.5,False)
 else:
  s.vd(250,50,125,225,225,'15' if mut!='wrong_length' else '16')
  for i,t in enumerate(P3DATA):s.text(345,186+8*i,t if mut!='wrong_address' or i!=2 else 'Ø10 сквозное, центр (4; 0).',3.5,False)
  s.text(180,337,'O',5);s.line((180,330),(180,323),.3)
 for i,t in enumerate(NOTES):s.text(405,325+8*i,t,3.5,False)
 r=R['definitions'][k]
 form1(s,designation=r['designation'],name=r['name'],material='',scale='2:1' if k=='P1' else '5:1',page_format='А2',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':
 for k in ('P1','P2','P3'):render_part(ROOT/(k+'.step'),ROOT/(k+'.pdf'),k)
