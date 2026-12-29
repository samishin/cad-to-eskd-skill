"""One-sheet source-bound educational drawing."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(145+2*p[0],165-2*p[1])
L=lambda p:(350+2*p[0],165-2*p[1])
A=lambda p:(550+2*p[0],165-2*p[1])
B=lambda p:(745+2*p[0],165-2*p[1])
T=lambda p:(145+2*p[0],305-2*p[1])
D=lambda p:(350+2*p[0],305-2*p[1])
C=lambda p:(550+2*p[0],305-2*p[1])
G=lambda p:(745+2*p[0],305-2*p[1])
MAP=dict(F=F,L=L,A=A,B=B,T=T,D=D,C=C,G=G)
@lru_cache(maxsize=3)
def actual(path,digest):return views(read_model(path))
def segments(data,keys):
 seen=set()
 for k in keys:
  for row in data[k]:
   # OCC HLR emits several projected straight edges as sampled curves.
   # Collapse only physically collinear actual rows, never approximate a curve.
   if len(row)>2 and math.dist(row[0],row[-1])>1e-8:
    a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy)
    if max(abs((q[0]-a[0])*dy-(q[1]-a[1])*dx)/m for q in row)<1e-7:row=[a,b]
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
def pair(fn,ends,outs,d,lab):
 for p,o in zip(ends,outs):
  tip=add(fn(p),o,2.5);anchor=add(add(tip,d,-(6 if lab=='В' else 16)),o,9);MARKS.append((tip,d,o,lab,anchor))
pair(T,[(-24,0),(30,0)],[(-1,0),(1,0)],(0,-1),'А')
r=math.sqrt(891)
pair(T,[(3,-r),(3,r)],[(0,1),(0,-1)],(-1,0),'Б')
pair(F,[(-24,8),(math.sqrt(644),8)],[(-1,0),(1,0)],(0,-1),'В')
pair(F,[(-24,22),(math.sqrt(896),22)],[(-1,0),(1,0)],(0,1),'Г')
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
NOTES=['1. Материал, масса, допуски,','    шероховатость и технология не заданы.','2. Учебная КД. Не для производства.']
LABELS=[('А–А',550,211),('Б–Б',745,211),('В–В',550,392),('Г–Г',745,392),('Д',350,90),('Е',350,230)]
TABLE=['Начало X, Y, Z — центр нижнего торца.',
'На виде сверху X вправо, Y вверх; на виде Е Y вниз.',
'Центр наружной сферы: X=0, Y=0, Z=24.',
'Плоская наружная грань: X=-24.',
'Ось полости X=3, Y=0, параллельна Z.',
'Полость — нижняя половина эллипсоида вращения.',
'Экваториальный диаметр 44, полярная полуось 18.',
'Центр образующей эллипса: X=3, Y=0, Z=24.',
'О1 — отдельное глухое отверстие; глубина от Z=24.',
'А–А: Y=0; Б–Б: X=3; В–В: Z=8; Г–Г: Z=22.',
'Полные разрезы, задние контуры без штриховки.',
'* Размер для справок.']
ROWS=[('О1','27','0','3','4')]
LEADS=[
 (F((30*math.cos(math.radians(20)),24-30*math.sin(math.radians(20)))),F((48*math.cos(math.radians(20)),24-48*math.sin(math.radians(20)))),(277,F((48*math.cos(math.radians(20)),24-48*math.sin(math.radians(20))))[1]),'Сфера R30'),
 (T((27+1.5/math.sqrt(2),1.5/math.sqrt(2))),(240,276),(256,276),'О1')]
AXES=[]
def axes(fn,extent,cavity=False,hole=False):
 cx,cy=fn((0,0));anc=[(cx,cy)]
 if cavity:anc.append(fn((3,0)))
 if hole:anc.append(fn((27,0)))
 AXES.append(((cx-extent[0],cy),(cx+extent[1],cy),tuple(anc)))
 AXES.append(((cx,cy-extent[2]),(cx,cy+extent[2]),((cx,cy),)))
 if cavity:
  px,py=fn((3,0));AXES.append(((px,py-extent[3]),(px,py+extent[3]),((px,py),)))
 if hole:
  px,py=fn((27,0));AXES.append(((px,py-6),(px,py+6),((px,py),)))
axes(T,(44,56,65,47),True,True)
axes(D,(53,64,65,0))
axes(C,(53,64,65,24),True)
axes(G,(53,64,65,47),True,True)
for fn in (F,L,A,B):
 x,y=fn((0,0));AXES.append(((x,y-53),(x,y+5),((x,y-24),)))
x,y=A((3,0));AXES.append(((x,y-53),(x,y-7),((x,y-24),)))
x,y=A((27,0));AXES.append(((x,111),(x,130),((x,121),)))
def view_arrow(s,tip,d,lab,anchor):
 s.line(add(tip,d,-15),tip,.3);b=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(b[0]-w*d[1],b[1]+w*d[0]),(b[0]+w*d[1],b[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
DAR=((96,132),(1,0),'Д',(74,132))
EAR=((163,166),(0,-1),'Е',(175,186))
def grid(s,x,y0,rows,mut):
 for v in x:s.line((v,y0),(v,y0+8*len(rows)),.3)
 for i in range(len(rows)+1):s.line((x[0],y0+8*i),(x[-1],y0+8*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):
   if mut=='wrong_hole_address' and row[0]=='О1' and j==1:t='26'
   s.text((x[j]+x[j+1])/2,y0+8*i+6,t,3.5)
DIMH=[(109,181,192,165,165,'⌀36*'),(512,600,92,117,117,'⌀44')]
DIMV=[(55,117,165,97,109,'24'),(821,117,153,789,745,'18')]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for n in ('F','L','T','D'):outline(s,gs['T'] if mut=='wrong_bottom' and n=='D' else gs[n],MAP[n])
 for n in ('A','B','C','G'):
  g=gs[n]
  if mut!='missing_hatch':hatch(s,closed_loops(gs['G']['section'] if mut=='wrong_C_hatch' and n=='C' else g['section']),MAP[n])
  outline(s,gs['A']['full'] if mut=='wrong_B' and n=='B' else {'sharp':g['section'],'silhouette':[]} if mut=='no_rear_C' and n=='C' else g['full'],MAP[n])
 if mut=='false_gap_hatch':hatch(s,[[(26,3),(28,3),(28,5),(26,5),(26,3)]],C)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,add(anchor,d,-10) if mut=='old_role_label' and lab=='В' else anchor,mut)
 for t,x,y in LABELS:s.text(x,y,t,7)
 for a in (DAR,EAR):view_arrow(s,*a)
 for x0,x1,y,e0,e1,t in DIMH:s.hd(x0,x1,y,e0,e1,t)
 for x,y0,y1,e0,e1,t in DIMV:s.vd(x,y0,y1,e0,e1,t)
 for a,b,c,t in LEADS:s.leader(a,b,c,t.replace('R30','R29') if mut=='wrong_sphere' else t)
 for a,b,c in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=c,width=.3)
 s.text(62,424,'Координаты отверстия',5,False);grid(s,[62,92,116,140,164,205],432,[('Адрес','X','Y','⌀','Глубина')]+ROWS,mut)
 s.text(230,424,'Геометрические адреса',5,False)
 for i,t in enumerate(TABLE):s.text(230,436+8*i,t.replace('X=3','X=4') if mut=='wrong_cavity_address' else t,3.5,False)
 if mut=='glyph_collision':s.line((230,434),(290,434),.6)
 for i,t in enumerate(NOTES):s.text(652,512+7*i,t,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0411.step',ROOT/'SPURV-0411.pdf')
