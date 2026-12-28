"""One A1, two actual orthogonal views and three true full sections."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops
from sheet_style import S,U
from form1_layout import form1
F=lambda q:(85+2*q[0],140-2*q[1])
T=lambda q:(85+2*q[0],390-2*q[1])
A=lambda q:(500+2*q[0],145-2*q[1])
B=lambda q:(500+2*(q[0]+80),300-2*q[1])
C=lambda q:(500+2*(q[0]+80),440-2*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen and math.dist(p,q)>1e-8:s.line(p,q,.6);seen.add(k)
def section(s,g,fn,name,mut=None):
 loops=closed_loops(g['section'])
 if mut!='no_'+name+'_hatch':
  path=s.c.beginPath()
  for l in loops:
   pp=[fn(q) for q in l];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_removed_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,tip,d,o,lab,pos):
 x,y=tip;dx,dy=d;ox,oy=o;s.line((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
 s.line((x-15*dx,y-15*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*pos,lab,7)
# Section planes on actual top projection. Mark line directions correspond to
# +Y, +X and +X respectively; real full cut views are not removed sections.
MARKS=[((73,380),(0,-1),(-1,0),'А',(71,405)),((337,380),(0,-1),(1,0),'А',(339,405)),
       ((145,218),(1,0),(0,-1),'Б',(123,225)),((145,402),(1,0),(0,1),'Б',(123,411)),
       ((261,218),(1,0),(0,-1),'В',(239,225)),((261,402),(1,0),(0,1),'В',(239,411))]
# Direct dimensions. All addresses are actual contour extrema, not virtual
# rounded corners. Width channel6 is measured on its straight sides.
HD=[(85,325,26,104,104,'120'),(85,113,45,104,80,'14'),(113,185,45,80,80,'36'),
    (229,301,45,90,90,'36'),(301,325,45,90,104,'12'),
    (141,153,62,102,102,'6'),(85,141,163,140,110,'28'),
    (85,109,420,390,326,'12'),(109,189,420,326,326,'40'),
    (85,221,204,230,294,'68'),(221,301,204,294,294,'40')]
VD=[(35,104,140,85,85,'18'),(60,92,112,147,147,'10'),(60,112,140,147,85,'14'),
    (35,230,390,85,85,'80'),(58,286,366,149,149,'40'),(58,366,390,149,85,'12'),
    (350,254,334,261,261,'40'),(350,230,254,325,261,'12'),
    (204,370,390,185,185,'10'),(340,230,250,301,301,'10'),
    (685,240,300,660,660,'30'),(480,264,286,500,556,'11'),
    (478,390,440,500,500,'25'),(685,404,420,660,604,'8')]
q=1/math.sqrt(2)
# R1 actual aperture lower-right corner, R4 pocket1 upper-left, R6 pocket2 upper-right.
RADS=[(F((33,15)),2,(q,q),23,22,'R1','outside'),
      (T((16,48)),8,(-q,-q),23,25,'R4','inside'),
      (T((102,62)),12,(q,-q),23,-25,'R6','inside')]
def radial(s,c,r,unit,lead,shelf,label,kind):
 sign=1 if kind=='outside' else -1
 tip=(c[0]+r*unit[0],c[1]+r*unit[1]);bend=(tip[0]+sign*lead*unit[0],tip[1]+sign*lead*unit[1]);end=(bend[0]+shelf,bend[1]);s.leader(tip,bend,end,label)
NOTES=['1. К1 и К2 — раздельные карманы.',
       '    Каждый имеет четыре угла',
       '    указанного радиуса.',
       '2. К3 проходит через бурт П1',
       '    и перемычку до кармана К1.',
       '    К2 и П2 канал не затрагивает.',
       '3. К3 — контур из четырех углов R1.',
       '4. Материал, допуски, шероховатость',
       '    и технология не заданы.',
       '5. Учебная КД. Не для производства.']
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
 s.rect(20,5,836,589,.6)
 f,t,a,b,c=actual(str(Path(step).resolve()),sha(step))
 for g,fn in [(f,F),(t,T)]:outline(s,g,fn)
 for g,fn,name in [(a,A,'A'),(b,B,'B'),(c,C,'C')]:section(s,g,fn,name,mut)
 for p,lab in [((620,58),'А–А'),((580,218),'Б–Б'),((580,370),'В–В')]:s.text(*p,lab if mut!='wrong_label' else 'Г–Г',7)
 for tip,d,o,lab,pos in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,pos)
 for i,(x,y,z,a0,b0,w) in enumerate(HD):s.hd(x,y,z,a0,b0,'99' if mut=='dim'+str(i) else w)
 for i,(x,y,z,a0,b0,w) in enumerate(VD):s.vd(x,y,z,a0,b0,'99' if mut=='vd'+str(i) else w)
 for i,row in enumerate(RADS):radial(s,*row[:-2],('R9' if mut=='rad'+str(i) else row[-2]),row[-1])
 for p,lab in [((149,328),'К1'),((261,298),'К2'),((149,383),'П1'),((265,243),'П2')]:s.text(*p,lab if mut!='wrong_address' else 'К0',5)
 # Channel identity attached to actual opening on front view.
 s.leader((153,102),(169,90),(190,90),'К3' if mut!='wrong_channel_address' else 'К2')
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 540,451+i*6.5,w if mut!='wrong_connectivity' or i!=5 else '    К2 и П2 затронуты каналом.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0316.step',ROOT/'SPURV-0316.pdf')
