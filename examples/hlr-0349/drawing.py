"""One A1, first-angle opening views and three actual full cuts; authority-bound Ra."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,read,views,closed_loops
from check_model import sha
from sheet_style import S,U
from form1_layout import form1
from centerlines import draw_center
F=lambda q:(160+q[0],142-q[1])
T=lambda q:(160+q[0],308-q[1])
L=lambda q:(398+q[0],142-q[1])
A=lambda q:(490+2*q[0],160-2*q[1])
B=lambda q:(490+2*q[0],350-2*q[1])
C=lambda q:(490+2*q[0],530-2*q[1])
MAP={'F':F,'T':T,'L':L,'A':A,'B':B,'C':C}
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen and math.dist(p,q)>1e-8:s.line(p,q,.6);seen.add(k)
def section(s,g,fn,name,mut):
 loops=closed_loops(g['section'])
 if mut!='no_'+name+'_hatch':
  path=s.c.beginPath()
  for l in loops:
   pp=[fn(q) for q in l];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1440,3):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_section_only':
  for l in loops:
   for p,q in zip(l,l[1:]):s.line(fn(p),fn(q),.6)
 else:outline(s,g['full'],fn)
def xy(c,v,t):return (c[0]+v[0]*t,c[1]+v[1]*t)
MARKS=[((146,286),(0,-1),'А',(139,307),(-1,0)),((298,286),(0,-1),'А',(305,307),(1,0)),
       ((146,242),(0,-1),'Б',(139,263),(-1,0)),((298,242),(0,-1),'Б',(305,263),(1,0)),
       ((222,210),(-1,0),'В',(245,212),(0,-1)),((222,320),(-1,0),'В',(245,326),(0,1))]
def direction(s,tip,d,lab,pos,o):
 base=xy(tip,d,-5.2);e=(-d[1],d[0]);w=5.2*math.tan(math.radians(17.5/2))
 s.line(xy(tip,o,2.5),xy(tip,o,-5.5),.8);s.line(xy(tip,d,-16),tip,.6)
 s.poly([tip,xy(base,e,w),xy(base,e,-w)],fill=1);s.text(*pos,lab,7)
# Dimensions at actual 1:1 or 2:1 addressed HLR points. Tolerance text is symmetric per authorial source, not a fit.
HD=[('F',160,284,156,142,142,'124',1,False),('F',214,230,65,98,98,'16±0,1',1,True),
    ('L',370,382,156,128,128,'12±0,1',1,True),('L',326,338,156,128,128,'12±0,1',1,True),
    ('A',606,622,19,36,36,'⌀8±0,05',2,True),('B',541,555,208,226,226,'⌀7±0,1',2,True)]
VD=[('F',124,80,142,160,160,'62',1,False),('T',108,220,308,160,160,'88',1,False),
    ('F',298,98,106,230,230,'8±0,1',1,True),
    ('L',361,118,128,370,370,'10±0,1',1,True),('L',317,118,128,326,326,'10±0,1',1,True),
    ('A',767,36,140,622,622,'52±0,1',2,False),('B',767,226,326,555,555,'50±0,1',2,False)]
def short_v(s,x,a,b,xa,xb,label):
 for y,z in ((a,xa),(b,xb)):s.line((z,y),(x+(-2 if x<z else 2),y),.3)
 s.line((x,a-6),(x,b+6),.3);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.dtext(x-1.8,a-9,label,True)
LEADS=[('F',(222,98),(245,87),(260,87),'B'),('L',(376,118),(405,106),(425,106),'A'),('L',(332,118),(344,100),(359,100),'C')]
CENTERS=[((222,286),(249,270),(268,270),'D'),((189,242),(176,230),(161,230),'E')]
def center_leader(s,tip,bend,end,label):
 s.line(tip,bend,.3);s.line(bend,end,.3);s.text((bend[0]+end[0])/2,bend[1]-1.5,label,3.5)
# Separate addressed cylinder-wall signs, no material-removal bar and no default/general Ra.
ROUGH=[('A',(606,56),(555,28),(510,28),'Ra 1,6'),('B',(541,246),(490,217),(445,217),'Ra 3,2')]
def rough(s,tip,bend,end,label):
 s.line(tip,bend,.3);s.line(bend,end,.3)
 d=(tip[0]-bend[0],tip[1]-bend[1]);v=math.hypot(*d);s.arrow(*tip,d[0]/v,d[1]/v)
 # Basic two unequal arms, shelf from long arm top; no removal-method bar/circle.
 x=end[0]+5;y=end[1];s.line((x-2.5,y-4),(x,y),.3);s.line((x,y),(x+4.5,y-7.8),.3)
 s.line((x+4.5,y-7.8),(x+31,y-7.8),.3)
 s.text(x+17.5,y-9.3,label,3.5)
TABLE=[('Адрес','Ось','X центра','Y центра','Z ниж.'),
       ('A','X','—','22','14'),('B','Y','62','—','36'),('C','X','—','66','14'),('D','Z','62','22','—'),('E','Z','29','66','—')]
NOTES=['1. Неуказанные отклонения', '    линейных размеров ±0,2 мм.', '2. Ra 1,6 — все цилиндрические', '    участки D; Ra 3,2 — участки E.', '    Остальные поверхности', '    в учебной задаче не нормируют.', '3. Материал, посадки и технология', '    не заданы.', '4. A, B, C — сквозные.', '    D, E — глухие от верхней грани.', '    Группы: A–B–D; C–E.', '5. Учебная КД. Не для производства.']
AXES=[((215,286),(229,286),((222,286),)),((222,278),(222,294),((222,286),)),((181,242),(197,242),((189,242),)),((189,234),(189,250),((189,242),)),
      ((614,30),(614,145),()),((548,220),(548,332),()),((534,400),(534,515),())]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for name in ('F','T','L'):outline(s,gs[name],MAP[name])
 for name in ('A','B','C'):
  g=gs['A'] if mut=='wrong_B_plane' and name=='B' else gs[name]
  fn=(lambda q:(490+3*q[0],350-3*q[1])) if mut=='wrong_B_scale' and name=='B' else MAP[name]
  section(s,g,fn,name,mut)
 for p,lab in [((725,20),'А–А (2:1)'),((725,210),'Б–Б (2:1)'),((620,391),'В–В (2:1)')]:s.text(*p,lab,7)
 for tip,d,lab,pos,o in MARKS:direction(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,lab,pos,o)
 for a,b,anchors in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=anchors,width=.3)
 for i,(name,l,r,y,ya,yb,label,sc,short) in enumerate(HD):s.hd(l,r,y,ya,yb,'99' if mut==f'hd{i}' else label,short=short)
 for i,(name,x,a,b,xa,xb,label,sc,short) in enumerate(VD):
  (short_v if short else lambda s,*args:s.vd(*args))(s,x,a,b,xa,xb,'99' if mut==f'vd{i}' else label)
 for i,(name,p,q,r,label) in enumerate(LEADS):s.leader(p,q,r,'A' if mut=='wrong_address' and i==0 else label)
 for i,(tip,bend,end,label) in enumerate(CENTERS):center_leader(s,tip,bend,end,'E' if mut=='swap_centers' and i==0 else label)
 for i,(name,tip,bend,end,label) in enumerate(ROUGH):
  if mut=='Ra_missing' and i==0:continue
  rough(s,(tip[0]-8,tip[1]) if mut=='Ra_wrong_surface' and i==0 else tip,bend,end,ROUGH[1-i][-1] if mut=='Ra_swap' else label)
 if mut=='Ra_general':s.rough(770,25,'6,3')
 cols=[80,132,180,226,272,318];y0=397;dy=12
 for i in range(7):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.3)
 for x in cols:s.line((x,y0),(x,y0+6*dy),.3)
 for i,row in enumerate(TABLE):
  for j,w in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,'23' if mut=='wrong_coordinate' and (i,j)==(1,3) else w,3.5)
 s.text(80,387,'Координаты, мм',5,False);s.text(80,480,'Начало — левый передний нижний угол.',3.5,False)
 s.text(80,488,'X вправо, Y вглубь, Z вверх.',3.5,False);s.text(80,496,'D и E — глубины от верхней грани.',3.5,False)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 600,451+i*6.5,w if mut!='wrong_tolerance' or i!=1 else '    линейных размеров ±0,3 мм.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='1:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0349.step',ROOT/'SPURV-0349.pdf')
