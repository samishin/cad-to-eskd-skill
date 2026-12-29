"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(145+2*p[0],175-2*p[1])
A=lambda p:(340+2*p[0],175-2*p[1])
B=lambda p:(540+2*p[0],175-2*p[1])
V=lambda p:(730+2*p[0],175-2*p[1])
T=lambda p:(145+2*p[0],315-2*p[1])
D=lambda p:(340+2*p[0],315-2*p[1])
G=lambda p:(540+2*p[0],315-2*p[1])
C=lambda p:(730+2*p[0],350-2*p[1])
F2=lambda p:(145+2*p[0],473-2*p[1])
MAP=dict(F=F,F2=F2,A=A,B=B,V=V,T=T,D=D,G=G,C=C)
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
def radial_marks(fn,theta,lab,reverse=False):
 a=math.radians(theta);u=(math.cos(a),math.sin(a))
 direction=(-math.sin(a),math.cos(a));d=(direction[0],direction[1] if reverse else -direction[1])
 for k in (-1,1):
  p=(34*k*u[0],34*k*u[1]);p=(p[0],-p[1]) if reverse else p
  o=(k*u[0],k*u[1] if reverse else -k*u[1])
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,lab,anchor))
radial_marks(T,0,'А');radial_marks(D,60,'Б',True);radial_marks(T,120,'В');radial_marks(D,90,'Д',True)
for x,o in [(-22*math.cos(math.radians(30)),(-1,0)),(22,(1,0))]:
 tip=add(F((x,13)),o,2.5);d=(0,1);anchor=add(add(tip,d,-16),o,9);MARKS.append((tip,d,o,'Г',anchor))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
TABLE=['Начало X, Y, Z — центр нижнего торца.',
'На виде сверху X вправо, Y вверх; на виде Ж Y вниз.',
'Углы от +X против часовой стрелки на виде сверху.',
'Перемычки 1, 2, 3 имеют общую внутреннюю ось.',
'Угловые координаты перемычек приведены в таблице.',
'О1, О2 — сквозные отверстия верхнего фланца.',
'Н1, Н2 — сквозные отверстия нижнего фланца.',
'А–А: 0°; Б–Б: 60°; В–В: 120°; Д–Д: 90°.',
'Г–Г: Z=13; полный разрез, задний фланец без штриховки.']
ROWS=[('О1','25','0','4'),('О2','0','-25','5'),('Н1','-27','0','6'),('Н2','0','25','5')]
WROWS=[('1','-25°','25°'),('2','95°','150°'),('3','215°','285°')]
def pol(r,t):t=math.radians(t);return (r*math.cos(t),r*math.sin(t))
LEADS=[
 (T((25+2/math.sqrt(2),2/math.sqrt(2))),(228,280),(242,280),'О1'),
 (T((-2.5/math.sqrt(2),-25-2.5/math.sqrt(2))),(118,400),(103,400),'О2'),
 (D((-27-3/math.sqrt(2),-3/math.sqrt(2))),(251,350),(267,350),'Н1'),
 (D((-2.5/math.sqrt(2),-25-2.5/math.sqrt(2))),(311,400),(294,400),'Н2'),
 (G(pol(22,-15)),(621,365),(636,365),'1'),
 (G(pol(22,122.5)),(479,240),(463,240),'2'),
 (G(pol(22,250)),(480,394),(463,394),'3')]
AXES=[
 ((145,119),(145,180),(145,150)),((145,416),(145,478),(145,448)),
 ((340,119),(340,180),(340,150)),((540,119),(540,180),(540,150)),((730,119),(730,180),(730,150)),((730,294),(730,355),(730,325)),
 ((145-60,315),(145+60,315),(T((0,0)),T((25,0)))),
 ((145,243),(145,387),(T((0,0)),T((0,-25)))),
 ((195,306),(195,324),T((25,0))),((136,365),(154,365),T((0,-25))),
 ((340-72,315),(340+72,315),(D((0,0)),D((-27,0)))),
 ((340,255),(340,375),(D((0,0)),D((0,-25)))),
 ((286,305),(286,325),D((-27,0))),((331,365),(349,365),D((0,-25))),
 ((540-72,315),(540+72,315),(G((0,0)),G((-27,0)))),
 ((540,243),(540,387),(G((0,0)),G((0,25)))),
 ((486,305),(486,325),G((-27,0))),((531,265),(549,265),G((0,25))),
 ((286,159),(286,179),(286,169)),((390,119),(390,139),(390,129)),
 ((780,334),(780,354),(780,344)),((680,294),(680,314),(680,304))]
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
DAR=((174,178),(0,-1),'Ж',(186,190))
SAR=((219,149),(-1,0),'К',(235,142))
def grid(s,x,y0,rows,mut):
 for v in x:s.line((v,y0),(v,y0+8*len(rows)),.3)
 for i in range(len(rows)+1):s.line((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):
   if mut=='wrong_hole_address' and row[0]=='О1' and j==1:t='24'
   if mut=='wrong_web_angle' and row[0]=='2' and j==1:t='96°'
   s.text((x[j]+x[j+1])/2,y0+8*i+6,t,3.5)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','F2','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','V','C','G'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if mut=='no_rear_G' and n=='G' else g['full'],MAP[n])
 if mut=='false_gap_hatch':hatch(s,[[(14,15),(16,15),(16,20),(14,20),(14,15)]],G)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 for t,x,y in [('А–А',340,200),('Б–Б',540,200),('В–В',730,200),('Д–Д',730,380),('Г–Г',540,410),('Ж',340,235),('К',145,402)]:s.text(x,y,t,7)
 for aa in (DAR,SAR):view_arrow(s,*aa)
 s.hd(85,205,100,123,123,'⌀60')
 s.hd(77,213,205,175,175,'⌀68')
 s.vd(38,123,175,85,77,'26')
 s.vd(50,135,175,85,77,'20')
 s.vd(62,163,175,77,77,'6')
 s.hd(312,368,190,175,175,'⌀28')
 # R22 is the actual cylindrical sector radius (not a fictitious full circle).
 a=G((0,0));b=G(pol(22,10));s.line(a,b,.3);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);s.arrow(*b,dx/m,dy/m);s.text(555,309,'R22' if mut!='wrong_radius' else 'R23',3.5)
 for a,b,c,t in LEADS:s.leader(a,b,c,t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c if isinstance(c[0],tuple) else (c,),width=.3)
 s.text(260,429,'Координаты отверстий',5,False);grid(s,[260,290,315,340,365],437,[('Адрес','X','Y','⌀')]+ROWS,mut)
 s.text(388,429,'Перемычки',5,False);grid(s,[388,413,441,469],437,[('Адрес','Начало','Конец')]+WROWS,mut)
 s.text(480,429,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(480,441+9*i,t,3.5,False)
 if mut=='glyph_collision':s.line((480,426),(540,426),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0404.step',ROOT/'SPURV-0404.pdf')
