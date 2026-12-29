"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(145+2*p[0],185-2*p[1])
F2=lambda p:(340+2*p[0],185-2*p[1])
A=lambda p:(540+2*p[0],185-2*p[1])
B=lambda p:(730+2*p[0],185-2*p[1])
T=lambda p:(145+2*p[0],330-2*p[1])
D=lambda p:(340+2*p[0],330-2*p[1])
G=lambda p:(540+2*p[0],330-2*p[1])
C=lambda p:(730+2*p[0],330-2*p[1])
MAP=dict(F=F,F2=F2,A=A,B=B,T=T,D=D,G=G,C=C)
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
from geometry import L,U as UP,world
SECTIONS=R['independent_analytic_witness']['diametral_section_proof']
for fn,key,lab,reverse in [(D,'A_lower_blind','А',True),(T,'B_upper_blind','Б',False)]:
 g=SECTIONS[key];dx,dy=g['unit_xy_direction'];lo=min(g['lower_chord'][0],g['upper_clipped_chord'][0]);hi=max(g['lower_chord'][1],g['upper_clipped_chord'][1]);d=(-dy,dx if reverse else -dx)
 for t,k in [(lo,-1),(hi,1)]:
  o=(k*dx,k*dy*(1 if reverse else -1));p=(t*dx,t*dy*(-1 if reverse else 1))
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,lab,anchor))
def ex(e,axis):
 cx,cy,a,A,B=e;t=math.radians(a)
 return (cx if axis==0 else cy)-math.hypot(A*(math.cos(t) if axis==0 else math.sin(t)),B*(math.sin(t) if axis==0 else math.cos(t))), (cx if axis==0 else cy)+math.hypot(A*(math.cos(t) if axis==0 else math.sin(t)),B*(math.sin(t) if axis==0 else math.cos(t)))
for fn,z,e,axis,lab in [(F,1,L,0,'В'),(F2,36,UP,1,'Г')]:
 for x,o in zip(ex(e,axis),[(-1,0),(1,0)]):
  tip=add(fn((x,z)),o,2.5);d=(0,1);anchor=add(add(tip,d,-16),o,9)
  if lab=='В' and o[0]<0:anchor=(anchor[0],anchor[1]-10)
  MARKS.append((tip,d,o,lab,anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — центр шейки на нижнем торце.',
'На виде сверху X вправо, Y вверх; на виде Д Y вниз.',
'Углы осей U от +X против часовой стрелки.',
'Начала локальных U, V — центры эллипсов.',
'Верхняя плоскость: U=17; сохранять U<=17.',
'Нижнее глухое: U=-14, V=0.',
'Верхнее глухое: U=14, V=0.',
'А–А и Б–Б: через ось шейки и центры глухих.',
'В–В: Z=1; Г–Г: Z=36; вынесенные сечения.',
'2a и 2b — длины большой и малой осей эллипса.']
ROWS=[('Нижний','-3','2','48','36','20°'),('Верхний','4','-2','44','34','-35°')]
lc=world(L,-14,0);uc=world(UP,14,0)
LEADS=[(D((lc[0]-2.5/math.sqrt(2),-lc[1]+2.5/math.sqrt(2))),(264,285),(247,285),'⌀5'),(T((uc[0]+2/math.sqrt(2),uc[1]+2/math.sqrt(2))),(215,342),(235,342),'⌀4')]
AXES=[
 ((145,105),(145,137),(145,130)),((145,150),(145,190),(145,166)),
 ((340,104),(340,190),(340,145)),
 ((540,104),(540,190),(540,145)),
 ((730,104),(730,190),(730,145)),
 ((88,330),(199,330),T((0,0))),((145,276),(145,384),T((0,0))),
 ((285,330),(397,330),D((0,0))),((340,275),(340,384),D((0,0))),
 ((528,330),(552,330),G((0,0))),((540,318),(540,342),G((0,0))),
 ((718,330),(742,330),C((0,0))),((730,318),(730,342),C((0,0))),
]
for fn,xx,yy,r in [(T,*uc,2),(D,lc[0],-lc[1],2.5),(G,*lc,2.5),(C,*uc,2)]:
 c=fn((xx,yy));AXES.extend([((c[0]-2*r-4,c[1]),(c[0]+2*r+4,c[1]),c),((c[0],c[1]-2*r-4),(c[0],c[1]+2*r+4),c)])
# Local U/V phase lines exactly through actual ellipse centers, not global origin.
LOCAL=[]
for fn,e,clip in [(G,L,None),(C,UP,17)]:
 cx,cy,t,a,b=e;u0=fn(world(e,-a-3,0));u1=fn(world(e,(clip if clip is not None else a)+3,0))
 v0=fn(world(e,0,-b-3));v1=fn(world(e,0,b+3));ce=fn((cx,cy))
 LOCAL.append((u0,u1,v0,v1,ce,e,fn))
 AXES.extend([(u0,u1,ce),(v0,v1,ce)])
# section blind centers actual projected distance along cut direction.
for fn,c,z0,z1 in [(A,lc,0,3),(B,uc,34,38)]:
 x=fn((math.hypot(*c),0))[0];AXES.append(((x,185-2*z1-4),(x,185-2*z0+4),(x,185-z1-z0)))
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
DAR=((165,188),(0,-1),'Д',(177,200))
SAR=((208,142),(-1,0),'Е',(226,136))
def local_label(s,u0,u1,v0,v1,ce,e,fn):
 # local axes are geometric; only positive U/V labels, no false datum.
 u=(math.cos(math.radians(e[2])),-math.sin(math.radians(e[2])));v=(u[1],-u[0])
 s.text(*add(u1,u,5),'U',3.5);s.text(*add(v1,v,5),'V',3.5)
def phasearc(s,entry,mut):
 u0,u1,v0,v1,c,e,fn=entry;t=e[2];r=27
 # Reference signed rotation between actual local major axis and parallel global +X.
 def p(a,r):
  a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
 # arc lies in clear geometry? hatch/axes are interrupted only at glyph field by placement outside.
 lo,hi=sorted((0,t));s.arc(*c,r,lo,hi-lo,.3)
 # correct tangents
 a,b=map(math.radians,(lo,hi));s.arrow(*p(lo,r),math.sin(a),math.cos(a));s.arrow(*p(hi,r),-math.sin(b),-math.cos(b))
 # label not on hatch: put off arc on separate note rather than unsupported in material.
 # Phase is already given in controlling table; angular reference arc shown only if clear.
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','F2','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','G','C'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if n in ('G','C') else g['full'],MAP[n])
 if mut=='false_circle':s.circle(*G(L[:2]),2*math.sqrt(L[3]*L[4]),.6)
 if mut=='false_clip':s.line(C(world(UP,17,0)),C(world(UP,22,0)),.6)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in [('А–А',540,210),('Б–Б',730,210),('В–В',540,412),('Г–Г',730,412),('Д',340,248),('Е',340,95)]:s.text(x,y,t,7)
 for aa in (DAR,SAR):view_arrow(s,*aa)
 # Overall axial station dimensions, physical neck diameter across actual silhouette.
 s.vd(45,109,185,145-2*16.49,145+2*ex(L,0)[0],'38')
 s.vd(58,131,185,145-2*16.49,145+2*ex(L,0)[0],'27')
 s.vd(71,167,185,145+2*ex(L,0)[0],145+2*ex(L,0)[0],'9')
 s.line((121,145),(169,145),.3);s.arrow(121,145,-1,0);s.arrow(169,145,1,0);s.dtext(145,143.4,'⌀24')
 s.hd(532,548,198,185,185,'⌀8')
 # Depths in separate true axial sections, not dimensions inferred from rear view.
 s.vd(607,179,185,A((math.hypot(*lc)+2.5,3))[0],A((math.hypot(*lc)+2.5,0))[0],'3' if mut!='wrong_depth' else '4')
 s.vd(795,109,117,B((math.hypot(*uc)+2,38))[0],B((math.hypot(*uc)+2,34))[0],'4')
 for i,(a,b,c,t) in enumerate(LEADS):
  if mut=='old_leader' and i==1:a,b,c=T((uc[0]+2/math.sqrt(2),uc[1]-2/math.sqrt(2))),(209,370),(227,370)
  s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c if isinstance(c[0],tuple) else (c,),width=.3)
 if mut=='old_axis':draw_center(s,(145,105),(145,143),anchors=((145,130),),width=.3)
 for e in LOCAL:local_label(s,*e)
 # Coordinate table controls centre, axes lengths and signed azimuth. Upper nominal
 # 2a is an underlying generating ellipse, not a dimension across missing apex.
 s.text(40,438,'Образующие эллипсы',5,False)
 x=[40,80,100,120,145,170,200];y0=445
 for v in x:s.line((v,y0),(v,y0+24),.3)
 for i in range(4):s.line((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate([('Пояс','X','Y','2a','2b','Угол U')]+ROWS):
  for j,t in enumerate(row):
   if mut=='wrong_address' and i==2 and j==5:t='35°'
   s.text((x[j]+x[j+1])/2,y0+8*i+6,t,3.5)
 s.text(225,438,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(225,450+9*i,t if mut!='wrong_clip' or i!=4 else t.replace('17','16'),3.5,False)
 if mut=='glyph_collision':s.line((225,435),(285,435),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0401.step',ROOT/'SPURV-0401.pdf')
