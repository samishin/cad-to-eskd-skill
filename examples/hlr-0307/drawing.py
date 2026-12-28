"""One A0, three verified orthogonal projections, five real normal sections."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops,normal_section,V
from sheet_style import S,U
from form1_layout import form1
F=lambda q:(470+2*q[0],140-2*q[1])
T=lambda q:(470+2*q[0],430-2*q[1])
L=lambda q:(110+2*q[0],140-2*q[1])
CENTERS=[(170,600),(470,600),(770,600),(880,300),(1060,300)]
FN=[lambda q,c=c:(c[0]+5*q[0],c[1]-5*q[1]) for c in CENTERS]
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen and math.dist(p,q)>.0001:s.line(p,q,.6);seen.add(k)
def section(s,g,fn,name,mut=None):
 loops=closed_loops(g['section'])
 if mut!='no_'+name+'_hatch':
  path=s.c.beginPath()
  for l in loops:
   pp=[fn(q) for q in l];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,2035,5):s.line((k,0),(k-841,841),.3)
  s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
# Physical section mark endpoints: normal planes on actual route stations.
MARKS=[((545,397),(1,0),(0,-1),'А',(525,390)),((545,463),(1,0),(0,1),'А',(525,469)),
       ((195,108),(1,0),(0,-1),'Б',(176,100)),((195,172),(1,0),(0,1),'Б',(176,180)),
       ((245,108),(1,0),(0,-1),'В',(226,100)),((245,172),(1,0),(0,1),'В',(226,180)),
       ((490,401),(1,0),(0,-1),'Г',(470,394)),((490,459),(1,0),(0,1),'Г',(455,467)),
       ((300,106),(1,0),(0,-1),'Д',(281,98)),((300,174),(1,0),(0,1),'Д',(281,182))]
def mark(s,tip,d,o,lab,pos):
 x,y=tip;dx,dy=d;ox,oy=o;s.line((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
 s.line((x-15*dx,y-15*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*pos,lab,7)
# Main path source dimensions attached to actual transition stations.
HD=[(470,510,475,448,448,'20'),(510,580,475,448,454,'35')]
VD=[(700,330,360,674,674,'15'),(700,260,330,670,674,'35'),(700,220,260,670,670,'20')]
RR=[([22,18,7],[18,14,5]),([24,18,5],[20,14,3]),([22,19,7],[18,15,5])]
RADS=[];q=1/math.sqrt(2)
# Direct dimensions on each actual section, no same-size copies.
for (cx,cy),(outer,inner) in zip(CENTERS,RR):
 w,h,r=outer;wi,hi,ri=inner
 # x-extremes in the middle of the vertical flat of each actual profile.
 HD += [(cx-2.5*wi,cx+2.5*wi,cy-2.5*h-15,cy,cy,str(wi)),
        (cx-2.5*w,cx+2.5*w,cy-2.5*h-29,cy,cy,str(w))]
 VD += [(cx+2.5*w+15,cy-2.5*hi,cy+2.5*hi,cx,cx,str(hi)),
        (cx+2.5*w+29,cy-2.5*h,cy+2.5*h,cx,cx,str(h))]
 # Outer lower-left corner and inner lower-right corner, actual loci.
 oc=(cx-5*(w/2-r),cy+5*(h/2-r));ic=(cx+5*(wi/2-ri),cy+5*(hi/2-ri))
 RADS.append((oc,5*r,(-q,q),24,-22,'R'+str(r),'outside'))
 RADS.append((ic,5*ri,(q,q),19,-17,'R'+str(ri),'inside'))
# Circles have distinct actual outer and inner diameters.
DIAM=[]
for c,outer,inner in [(CENTERS[3],45,35),(CENTERS[4],50,40)]:
 DIAM.append((c,outer,(q,-q),23,28,'⌀'+str(round(outer*2/5)),'outside'))
 DIAM.append((c,inner,(-q,q),18,-19,'⌀'+str(round(inner*2/5)),'inside'))
NOTES=['1. А–А, Б–Б, В–В — нормальные',
       '    сечения в серединах участков.',
       '2. Г–Г, Д–Д — на прямых концах.',
       '3. Форма переходов — по модели',
       '    СПУРВ.0307, ред. 01.',
       '4. Толщина переходов переменная,',
       '    не нормирована. Размеры контуров',
       '    наружных и внутренних заданы.',
       '5. Материал, допуски, шероховатость',
       '    и технология не заданы.',
       '6. Учебная КД. Не для производства.']
def radial(s,c,r,unit,lead,shelf,label,kind):
 sign=1 if kind=='outside' else -1
 tip=(c[0]+r*unit[0],c[1]+r*unit[1]);bend=(tip[0]+sign*lead*unit[0],tip[1]+sign*lead*unit[1]);end=(bend[0]+shelf,bend[1]);s.leader(tip,bend,end,label)
def axis_arc(s,c,r):
 # Explicit long and short curved center strokes, long at both ends and midpoint.
 # Angle radians, radial start -90°, end0°. Arc lengths paper mm, gap≈3.
 L=math.pi*r/2
 intervals=[(0,16),(19,22),(25,49),(52,55),(58,76),(79,82),(85,L)]
 for a,b in intervals:
  if b>a:s.arc(*c,r,-90+math.degrees(a/r),math.degrees((b-a)/r),.3)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=1189,841;s.c.setPageSize((1189*U,841*U));s.c.setTitle(R['designation']+' - '+R['name'])
 s.rect(20,5,1184,836,.6)
 f,t,l,sec=actual(str(Path(step).resolve()),sha(step))
 for g,fn in [(f,F),(t,T),(l,L)]:outline(s,g,fn)
 for i,(g,fn,lab) in enumerate(zip(sec,FN,['A','B','C','D','E'])):
  if mut=='substitute_section' and i==0:g=sec[1]
  if mut=='oblique_A' and i==0:
   th=math.radians(10);g=normal_section(read(step),V(37.5,0,0),V(math.cos(th),math.sin(th),0),V(-math.sin(th),math.cos(th),0))
  section(s,g,fn,lab,mut)
 for p,lab in [((170,500),'А–А (5:1)'),((470,500),'Б–Б (5:1)'),((770,500),'В–В (5:1)'),((880,218),'Г–Г (5:1)'),((1060,218),'Д–Д (5:1)')]:
  s.text(*p,lab if mut!='wrong_label' else 'Е–Е',7)
 for tip,d,o,lab,pos in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,pos)
 # Actual path centerlines. The right view is in direct first-angle projection,
 # on the left of the front. Main top projection exposes true 90° turn.
 s.center((465,430),(580,430),anchors=[(470,430),(510,430),(580,430)])
 axis_arc(s,(580,360),70)
 s.center((650,360),(650,215),anchors=[(650,360),(650,330),(650,260),(650,220)])
 # Cross-section axes centered on actual normal station coordinates.
 for i,c in enumerate(CENTERS):
  if i<3:w,h,_=RR[i][0];rx=w*2.5;ry=h*2.5
  else:rx=ry=[45,50][i-3]
  s.center((c[0]-rx-3,c[1]),(c[0]+rx+3,c[1]),anchors=[c])
  s.center((c[0],c[1]-ry-3),(c[0],c[1]+ry+3),anchors=[c])
 for i,(x,y,z,a0,b0,w) in enumerate(HD):s.hd(x,y,z,a0,b0,'99' if mut=='dim'+str(i) else w)
 for i,(x,y,z,a0,b0,w) in enumerate(VD):s.vd(x,y,z,a0,b0,'99' if mut=='vd'+str(i) else w)
 for i,row in enumerate(RADS+DIAM):radial(s,*row[:-2],('R99' if mut=='rad'+str(i) else row[-2]),row[-1])
 # Actual bend axis radius and independent 90° angle.
 c=(580,360);tip=(580+70*q,360+70*q);bend=(tip[0]+25*q,tip[1]+25*q);s.leader(tip,bend,(bend[0]+27,bend[1]),'R36' if mut=='wrong_bend_radius' else 'R35')
 s.line((580,430),(580,397),.3);s.line((650,360),(617,360),.3)
 s.arc(*c,40,270,90,.3);s.arrow(580,400,-1,0);s.arrow(620,360,0,-1);s.text(605,374,'95°' if mut=='wrong_angle' else '90°',3.5)
 for i,w in enumerate(NOTES):s.text(1066 if mut!='old_TT_position' else 540,699+i*6.5,w if mut!='fake_thickness' or i!=5 else '4. Толщина постоянная 2 мм.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А0',revision='01',mass_display='',audit_mutation=mut)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0307.step',ROOT/'SPURV-0307.pdf')
