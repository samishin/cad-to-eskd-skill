"""One A1 sheet; actual HLR, actual stepped/full and removed sections."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops
from sheet_style import S,U
from form1_layout import form1
F=lambda q:(78+2*q[0],126-2*q[1])
T=lambda q:(78+2*q[0],366-2*q[1])
L=lambda q:(350+2*(q[0]+90),126-2*q[1])
A=lambda q:(570+2*(q[0]+90),130-2*q[1])
B=lambda q:(555+2*q[0],265-2*q[1])
C=lambda q:(570+2*(q[0]+90),400-2*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen and math.dist(p,q)>1e-8:s.line(p,q,.6);seen.add(k)
def section(s,g,fn,name,mut=None,removed=False):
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
 if removed or mut==name+'_removed_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
 if mut=='fake_step_line' and name=='A':s.line(A((-45,0)),A((-45,32)),.6)
def trace(s,tip,d,lab,pos):
 x,y=tip;dx,dy=d;ox,oy=((-1,0) if x<100 else (1,0)) if lab=='Б' else ((0,-1) if y<200 else (0,1));s.line((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
 s.line((x-15*dx,y-15*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*pos,lab,7)
# paper dimension declarations, real source target coordinates
HD=[(78,318,38,62,62,'120')]
VD=[(48,62,126,78,78,'32'),(38,186,366,78,78,'90')]
# A has P3a at y70, P1 y20, x projection reversed y.
HD += [(600,620,50,66,66,'10'),(588,632,39,90,90,'22'),
       (702,718,50,66,66,'8'),(694,726,39,82,82,'16')]
VD += [(550,66,90,600,588,'12'),(770,66,82,718,726,'8')]
# B P2 center x95->745, mouth 12 (733..757), root 20 (725..765).
HD += [(733,757,186,201,201,'12'),(725,765,175,221,221,'20')]
VD += [(811,201,221,757,765,'10')]
# C P3b center at610, widths10/18
HD += [(600,620,321,336,336,'10'),(592,628,310,352,352,'18')]
VD += [(550,336,352,600,592,'8')]
# Direct plan dimensions: independently locate each slot from actual mouth edges.
HD += [(78,214,411,366,334,'68'),(280,318,411,366,366,'19'),
       (78,238,254,254,236,'80'),(238,290,254,236,236,'26')]
VD += [(105,334,366,78,78,'16'),(385,286,366,280,280,'40'),
       (396,186,216,318,318,'15')]
NOTES=[
 '1. Пазы П1, П2 и П3 раздельные.',
 '    П3а и П3б образуют один паз.',
 '2. Размеры и профили учебные.',
 '    Допуски, шероховатость,',
 '    материал и посадки не заданы.',
 '3. Технология не назначена.',
 '4. Учебная КД. Не для производства.'
]
TABLE=[]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
 s.rect(20,5,836,589,.6)
 f,t,l,a,b,c=actual(str(Path(step).resolve()),sha(step))
 for g,fn in [(f,F),(t,T),(l,L)]:outline(s,g,fn)
 section(s,a,A,'A',mut);section(s,b,B,'B',mut);section(s,c,C,'C',mut,removed=True)
 s.text(665,23,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(675,157,'Б–Б',7);s.text(665,292,'В–В',7)
 # A-A stepped plane x35 lower y0..45 and x98 upper y45..90
 for tip,pos in [((148,378),(126,389)),((274,174),(252,166))]:trace(s,tip,(1,0) if mut!='reverse_A' else (-1,0),'А',pos)
 # change of section plane at Y45, paper y276. Only thick corner strokes.
 for u,v in [((148,276),(148,284)),((148,276),(156,276)),((274,276),(266,276)),((274,276),(274,268))]:
  if mut!='missing_jog':s.line(u,v,.8)
 for tip,pos in [((66,326),(58,352)),((330,326),(338,352))]:trace(s,tip,(0,-1),'Б',pos)
 for tip,pos in [((298,174),(313,177)),((298,378),(312,383))]:trace(s,tip,(1,0),'В',pos)
 # C is the whole removed section at X=110, independent of stepped cut.
 for i,(x,y,z,a0,b0,w) in enumerate(HD):s.hd(x,y,z,a0,b0,str(float(w)+1).replace('.',',') if mut=='dim'+str(i) else w)
 for i,(x,y,z,a0,b0,w) in enumerate(VD):s.vd(x,y,z,a0,b0,'99' if mut=='vd'+str(i) else w)
 # plan labels on short direct leaders, actual visible mouth boundaries
 for tip,bend,end,label in [((116,334),(104,314),(84,314),'П1'),((256,344),(240,356),(221,356),'П2'),((254,216),(240,200),(221,200),'П3а'),((306,216),(331,201),(350,201),'П3б')]:
  s.leader(tip,bend,end,label if mut!='wrong_address' else 'П0')
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 540,451+i*6.5,w,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0293.step',ROOT/'SPURV-0293.pdf')
