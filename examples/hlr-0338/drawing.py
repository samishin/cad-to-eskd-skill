"""One A1, first-angle principal/end views and two independent real radial full cuts."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops,ANGLE
from sheet_style import S,U
from form1_layout import form1
F=lambda q:(160+2*q[0],290-2*q[1])
D=lambda q:(160+2*q[0],105-2*q[1])
T=lambda q:(160+2*q[0],440-2*q[1])
A=lambda q:(530+2*q[0],155-2*q[1])
B=lambda q:(530+2*q[0],350-2*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def entry_ring(row):
 return len(row)>20 and all(abs(math.hypot(*p)-12)<.0001 for p in row)
def outline(s,g,fn,suppress=False):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  if suppress and entry_ring(l):continue
  for a,b in zip(l,l[1:]):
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
 if mut==name+'_removed_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def add(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t)
MARKS=[]
for angle,lab in [(0,'А'),(ANGLE,'Б')]:
 v=(math.cos(math.radians(angle)),math.sin(math.radians(angle)));d=(-v[1],v[0])
 for sign in (-1,1):
  o=(v[0]*sign,v[1]*sign);p=add((160,105),o,90);pos=add(add(p,d,-21),o,3)
  MARKS.append((p,d,o,lab,pos))
def mark(s,p,d,o,lab,pos):
 s.line(add(p,o,2.5),add(p,o,-5.5),.8);s.line(add(p,d,-15),p,.3)
 # Cut direction only: explicit project style derived from Fig14; dimension arrows unchanged.
 h=5.5;w=h*math.tan(math.radians(17.5/2));b=add(p,d,-h);o0=(-d[1],d[0]);s.poly([p,add(b,o0,w),add(b,o0,-w)],fill=1);s.text(*pos,lab,7)
AXES=[((80,105),(240,105),((160,105),(208,105))),((160,25),(160,185),((160,105),)),((208,96),(208,114),((208,105),)),
      ((115,145),(145,145),((130,145),)),((130,130),(130,160),((130,145),)),
      ((80,440),(240,440),((160,440),)),((160,360),(160,520),((160,440),)),
      ((160,212),(160,299),()),((530,77),(530,162),()),((530,272),(530,357),()),
      ((578,137),(578,161),()),((580,328),(580,356),())]
# Direct diameter spans in full projections and actual tool-hole section walls.
# For F, visible hex flats x +/-22, collar x +/-29, flange x +/-36.
HD=[(88,232,312,290,290,'⌀72'),(102,218,194,252,252,'⌀58'),(116,204,207,218,218,'44'),
    (572,584,175,155,155,'⌀6'),(572,588,365,344,344,'⌀8'),(568,592,379,350,350,'⌀12')]
VD=[(45,218,290,116,88,'36'),(60,266,290,88,88,'12'),(60,252,266,102,88,'7'),(620,141,155,584,602,'7'),(620,332,350,588,602,'9')]
SHORT=(645,344,350,592,602,'3')
THREAD=(506,554,67,83,83,'M24×2-6H')
LEADS=[(D((24+3/math.sqrt(2),3/math.sqrt(2))),(246,65),(275,65),'О1'),
       (D((-15-6/math.sqrt(2),-20-6/math.sqrt(2))),(75,170),(48,170),'О2'),
       (A((-11.5,35.5)),(470,75),(418,75),'1×45°'),(B((-11.5,.5)),(470,375),(418,375),'1×45°')]
TABLE=[('Отв.','X','Y'),('О1','24','0'),('О2','-15','20')]
NOTES=['1. Резьба правая, сквозная.',
       '    Обозначение задано по ТЗ.',
       '2. В STEP нет винтовых витков.',
       '    Цилиндр — условная оболочка.',
       '3. О1 и О2 раздельные глухие',
       '    отверстия; О2 с цековкой.',
       '4. Материал, общие допуски,',
       '    шероховатость и технология',
       '    не заданы.',
       '5. Учебная КД. Не для производства.']
def short_v(s,x,a,b,xa,xb,label):
 for y,z in [(a,xa),(b,xb)]:s.line((z,y),(x+2,y),.3)
 s.line((x,a-6),(x,b+6),.3);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.dtext(x-1.8,a-9,label,True)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 f,d,t,a,b=actual(str(Path(step).resolve()),sha(step))
 outline(s,f,F);outline(s,d,D,suppress=mut!='show_entry_ring');outline(s,t,T,suppress=mut!='show_entry_ring')
 for g,fn,name in [(a,A,'A'),(b,B,'B')]:section(s,g,fn,name,mut)
 for p,lab in [((530,45),'А–А'),((530,245),'Б–Б')]:s.text(*p,lab if mut!='wrong_label' else 'В–В',7)
 # 2 mm on paper between true cylindrical proxy and nominal thread diameter.
 if mut!='missing_thread_arc':
  for p in ((160,105),(160,440)):s.arc(*p,24,40,360 if mut=='closed_thread_arc' else 270,.3)
 if mut!='missing_thread_line':
  for fn in (A,B):
   for r in (-12,12):s.line(fn((r,0)),fn((r,36)),.3)
 for p,q,anchors in AXES:
  if mut!='missing_axes':s.center(p,q,anchors=anchors)
 for p,d0,o,lab,pos in MARKS:mark(s,p,tuple(-v for v in d0) if mut=='reverse_A' and lab=='А' else d0,o,lab,pos)
 for i,(a0,b0,y,ya,yb,lab) in enumerate(HD):s.hd(a0,b0,y,ya,yb,'99' if mut=='hd'+str(i) else lab)
 for i,(x,a0,b0,xa,xb,lab) in enumerate(VD):s.vd(x,a0,b0,xa,xb,'99' if mut=='vd'+str(i) else lab)
 short_v(s,*SHORT[:-1],'9' if mut=='counter_depth_label' else SHORT[-1])
 a0,b0,y,ya,yb,lab=THREAD
 s.hd(a0+(2 if mut=='wrong_thread_anchor' else 0),b0-(2 if mut=='wrong_thread_anchor' else 0),y,ya,yb,'M24×1,5-6H' if mut=='wrong_thread' else lab)
 for i,(p,q,r,lab) in enumerate(LEADS):s.leader(p,q,r,'О2' if i==0 and mut=='swap_hole_address' else 'О1' if i==1 and mut=='swap_hole_address' else '2×45°' if i>=2 and mut=='wrong_chamfer_label' else lab)
 cols=[280,322,365,408];y0=417;dy=12
 s.text(cols[0],408,'Координаты центров отверстий, мм',5,False)
 for i in range(4):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.3)
 for x in cols:s.line((x,y0),(x,y0+3*dy),.3)
 for i,row in enumerate(TABLE):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,'-16' if mut=='wrong_coordinate' and (i,j)==(2,1) else tx,3.5)
 s.text(280,465,'На виде снизу X вправо, Y вниз.',3.5,False)
 s.text(280,473,'Начало — ось резьбы.',3.5,False)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 540,451+i*6.5,w if mut!='wrong_connectivity' or i!=4 else '3. О1 и О2 сквозные отверстия.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0338.step',ROOT/'SPURV-0338.pdf')
