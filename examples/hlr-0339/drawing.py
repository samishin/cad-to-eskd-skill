"""One A2, 2:1, actual principal/end and two independent full cuts."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,read,views,closed_loops
from check_model import sha
from sheet_style import S,U
from form1_layout import form1
from centerlines import draw_center
F=lambda q:(110+2*q[0],185-2*q[1])
T=lambda q:(110+2*q[0],285-2*q[1])
A=lambda q:(310+2*q[0],185-2*q[1])
B=lambda q:(480+2*q[0],185-2*q[1])
MAP={'F':F,'T':T,'A':A,'B':B}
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
  for k in range(0,1015,3):s.line((k,0),(k-420,420),.3)
  s.c.restoreState()
 if mut==name+'_section_only':
  for l in loops:
   for p,q in zip(l,l[1:]):s.line(fn(p),fn(q),.6)
 else:outline(s,g['full'],fn)
def xy(c,v,t):return (c[0]+v[0]*t,c[1]+v[1]*t)
MARKS=[((65,285),(0,-1),'А',(58,307),(-1,0)),((155,285),(0,-1),'А',(174,307),(1,0)),
       ((110,238),(-1,0),'Б',(130,237),(0,-1)),((110,332),(-1,0),'Б',(130,338),(0,1))]
def direction(s,tip,d,lab,pos,o):
 base=xy(tip,d,-5.2);e=(-d[1],d[0]);w=5.2*math.tan(math.radians(17.5/2))
 s.line(xy(tip,o,2.5),xy(tip,o,-5.5),.8);s.line(xy(tip,d,-16),tip,.6)
 s.poly([tip,xy(base,e,w),xy(base,e,-w)],fill=1);s.text(*pos,lab,7)
# Actual nominal spans 2:1, symmetric tolerances as explicitly authored.
HD=[('F',74,146,205,185,185,'⌀36±0,1',False,None),
    ('F',92,128,16,33,33,'⌀18±0,1',False,None),
    ('A',282,338,205,161,161,'⌀28±0,1',False,None),
    ('A',307,321,20,33,33,'⌀7',True,('+0,10','-0,05')),
    ('B',452,480,206,173,185,'14±0,1',False,None)]
HCH=2*math.sqrt(128)
VD=[('F',55,33,185,92,74,'76±0,2',False),
    ('F',65,81,161,92,82,'40±0,1',False),('F',65,161,185,74,74,'12±0,1',False),
    ('F',157,165,181,110+HCH,110+HCH,'8±0,1',False),('F',175,181,185,110+HCH,146,'2±0,1',True),
    ('A',358,33,65,321,321,'16±0,1',False)]
def short_v(s,x,a,b,xa,xb,label):
 for y,z in ((a,xa),(b,xb)):s.line((z,y),(x+(-2 if x<z else 2),y),.3)
 s.line((x,a-6),(x,b+6),.3);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.dtext(x-1.8,a-9,label,True)
OFFSET=(110,114,300,285,285,160,'2±0,1')
ROUGH=[('F',(133,121),(157,104),(205,104),'Ra 1,6'),('A',(321,49),(380,80),(426,80),'Ra 3,2')]
def rough(s,tip,bend,end,label):
 s.line(tip,bend,.3);s.line(bend,end,.3)
 d=(tip[0]-bend[0],tip[1]-bend[1]);v=math.hypot(*d);s.arrow(*tip,d[0]/v,d[1]/v)
 x=min(bend[0],end[0])+5;y=bend[1]
 s.line((x-2.5,y-4),(x,y),.3);s.line((x,y),(x+4.5,y-7.8),.3);s.line((x+4.5,y-7.8),(x+31,y-7.8),.3)
 s.text(x+17.5,y-9.3,label,3.5)
NOTES=['1. Конус задан номинальными', '    размерами; типоразмер не задан.', '2. Ra 1,6 — поверхность конуса;', '    Ra 3,2 — стенка отверстия.', '    Остальные поверхности', '    в учебной задаче не нормируют.', '3. Материал, посадки и технология', '    не заданы.', '4. Учебная КД. Не для производства.']
AXES=[((110,27),(110,191),()),((68,285),(152,285),((110,285),(114,285))),
      ((110,243),(110,285),((110,285),)),((110,302),(110,327),()),((114,275),(114,285),((114,285),)),
      ((310,28),(310,191),()),((314,28),(314,71),()),
      ((480,27),(480,185),())]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,589,415,.6)
 if mut=='tight_deviations':s.upper_dev_baseline_mm=2.1
 gs=actual(str(Path(step).resolve()),sha(step))
 for name in ('F','T'):outline(s,gs[name],MAP[name])
 for name in ('A','B'):
  g=gs['A'] if mut=='wrong_B_plane' and name=='B' else gs[name]
  fn=(lambda q:(480+3*q[0],185-3*q[1])) if mut=='wrong_B_scale' and name=='B' else MAP[name]
  section(s,g,fn,name,mut)
 for p,lab in [((355,16),'А–А'),((480,16),'Б–Б')]:s.text(*p,lab,7)
 for tip,d,lab,pos,o in MARKS:direction(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,lab,pos,o)
 for a,b,anchors in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=anchors,width=.3)
 for i,(name,l,r,y,ya,yb,label,short,dev) in enumerate(HD):
  s.hd(l,r,y,ya,yb,'99' if mut==f'hd{i}' else label,dev=('-0,10','+0,05') if mut=='swap_deviations' and i==3 else (('+0,1','-0,05') if mut=='wrong_precision' and i==3 else dev),short=short)
 for i,(name,x,a,b,xa,xb,label,short) in enumerate(VD):
  (short_v if short else lambda s,*args:s.vd(*args))(s,x,a,b,xa,xb,'99' if mut==f'vd{i}' else label)
 l,r,y,ya,yb,tx,label=OFFSET
 for x,yy in ((l,ya),(r,yb)):s.line((x,yy),(x,y+2),.3)
 s.line((l-5,y),(tx+7,y),.3);s.arrow(l,y,1,0);s.arrow(r,y,-1,0);s.dtext(tx,y-1.6,'3±0,1' if mut=='wrong_offset' else label)
 for i,(name,tip,bend,end,label) in enumerate(ROUGH):
  if mut=='Ra_missing' and i==0:continue
  rough(s,(tip[0]+12,tip[1]) if mut=='Ra_wrong_surface' and i==0 else tip,bend,end,ROUGH[1-i][-1] if mut=='Ra_swap' else label)
 if mut=='Ra_general':s.rough(540,20,'6,3')
 for i,w in enumerate(NOTES):s.text(470 if mut!='old_TT_position' else 410,286+i*6.5,w,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0339.step',ROOT/'SPURV-0339.pdf')
