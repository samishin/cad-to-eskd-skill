"""One A1: actual plan at 2:1, two radial full cuts at 4:1."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops
from sheet_style import S,U
from form1_layout import form1
O=(220,325)
T=lambda q:(O[0]+2*q[0],O[1]-2*q[1])
A=lambda q:(500+4*(q[0]-25),152-4*q[1])
B=lambda q:(500+4*(q[0]-25),357-4*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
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
def vec(a):
 t=math.radians(a);return (math.cos(t),-math.sin(t))
def ray(a,r):
 v=vec(a);return (O[0]+r*v[0],O[1]+r*v[1])
def add(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t)
def tangent(a):
 d=vec(a);return (d[1],-d[0])
# Arc dimension extents on paper, and actual CAD endpoint source radii.
ANGS=[(0,12,216,180,190,'12°'),(12,42,216,190,190,'30°'),(0,110,242,180,180,'110°'),
      (0,64,49,70,60,'64°'),(64,92,49,60,60,'28°')]
def angdim(s,a,b,r,ra,rb,label):
 for w,source in [(a,ra),(b,rb)]:s.line(ray(w,source),ray(w,r+(2 if r>source else -2)),.3)
 s.arc(*O,r,a,b-a,.3)
 # endpoints directed along outward arc tangent (arrowheads at dimension limits)
 d=tangent(a);s.arrow(*ray(a,r),-d[0],-d[1]);d=tangent(b);s.arrow(*ray(b,r),*d)
 p=ray((a+b)/2,r+6 if r>100 else r-7)
 s.text(p[0],p[1]+1.5,label,3.5)
# Separate full-cut marks on rays. Source plane direction is fixed by actual rotate.
MARKS=[]
for angle,lab in [(27,'А'),(78,'Б')]:
 v=vec(angle);d=tangent(angle)
 for r,sign in [(24,-1),(202,1)]:
  p=ray(angle,r);o=(v[0]*sign,v[1]*sign);pos=add(add(p,d,-21),o,3)
  MARKS.append((p,d,o,lab,pos))
def mark(s,p,d,o,lab,pos):
 s.line(add(p,o,2.5),add(p,o,-5.5),.8);s.line(add(p,d,-15),p,.3)
 s.arrow(*p,*d);s.text(*pos,lab,7)
# direct vertical sizes: section A from plane underside to flange end, section B down.
VD=[(789,88,152,780,760,'16'),(486,357,409,540,520,'13')]
# Short thickness at A left edge, thickness of whole ideal panel.
SHORT=(775,349,357,760,760,'2')
q=1/math.sqrt(2)
# center of true R3 meridian curves, not fillet approximation; a separate radius on plan.
RADS=[(ray(102,180),ray(102,205),(223,ray(102,205)[1]),'R90'),
      (ray(48,70),ray(48,115),(331,ray(48,115)[1]),'R35'),
      (A((90+3*q,5-3*q)),A((90-7*q,5+7*q)),(704,A((90-7*q,5+7*q))[1]),'R3'),
      (B((35-3*q,-3+3*q)),B((35+7*q,-3-7*q)),(585,B((35+7*q,-3-7*q))[1]),'R3')]
NOTES=['1. П1 — наружный сегмент вверх.',
       '2. П2 — внутренний сегмент вниз.',
       '3. Оба сгиба на 90°.',
       '    Номинальная толщина 2.',
       '4. Материал, допуски, шероховатость',
       '    и технология не заданы.',
       '5. Развертка не определена.',
       '6. Учебная КД. Не для производства.']
def short_v(s,x,a,b,xa,xb,label):
 for y,z in [(a,xa),(b,xb)]:s.line((z,y),(x+2,y),.3)
 s.line((x,a-6),(x,b+6),.3);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.dtext(x-1.8,a-9,label,True)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
 s.rect(20,5,836,589,.6)
 t,a,b=actual(str(Path(step).resolve()),sha(step));outline(s,t,T)
 for g,fn,name in [(a,A,'A'),(b,B,'B')]:section(s,g,fn,name,mut)
 for p,lab in [((640,76),'А–А (4:1)'),((640,269),'Б–Б (4:1)')]:s.text(*p,lab if mut!='wrong_label' else 'В–В (4:1)',7)
 # center of plan arc explicitly shown.
 s.line(add(O,(1,0),-6),add(O,(1,0),6),.3);s.line(add(O,(0,1),-6),add(O,(0,1),6),.3)
 for i,(a,b,r,ra,rb,label) in enumerate(ANGS):angdim(s,a,b,r,ra,rb,'99°' if mut=='ang'+str(i) else label)
 for p,d,o,lab,pos in MARKS:mark(s,p,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,pos)
 for i,(a,b,c,lab) in enumerate(RADS):s.leader(a,b,c,'R9' if mut=='rad'+str(i) else lab)
 for i,(x,a,b,xa,xb,lab) in enumerate(VD):s.vd(x,a,b,xa,xb,'99' if mut=='vd'+str(i) else lab)
 short_v(s,*SHORT[:-1],'9' if mut=='thickness_label' else SHORT[-1])
 s.text(770,181,'П1',5);s.text(530,432,'П2',5)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 540,451+i*6.5,w if mut!='wrong_direction' or i!=1 else '2. П2 — внутренний сегмент вверх.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0319.step',ROOT/'SPURV-0319.pdf')
