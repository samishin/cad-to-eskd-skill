"""One A1, three true HLR views, two full cuts and one removed section."""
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
B=lambda q:(550+2*q[0],265-2*q[1])
C=lambda q:(550+2*q[0],400-2*q[1])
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
  for k in range(0,1440,3):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if removed or mut==name+'_removed_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
 if mut=='C_full_instead' and name=='C':outline(s,g['full'],fn)
# source target points per actual visible view/cut
HD=[(78,318,411,366,366,'120'),(78,114,159,196,186,'18'),(114,286,159,186,186,'86'),
    (386,514,47,74,74,'64'),(514,530,47,74,126,'8')]
VD=[(30,196,366,78,78,'85'),(45,242,336,66,66,'47'),(45,336,366,66,78,'15'),
    (548,62,130,570,580,'34'),(519,225,265,538,550,'20'),(821,213,265,804,790,'26')]
# dedicated physical cut traces, 8 mm thick segment, arrow 2.5 mm from outside end.
MARKS=[((188,174),(1,0),(0,-1),'А',(159,180)),((188,378),(1,0),(0,1),'А',(166,389)),
       ((54,286),(0,-1),(-1,0),'Б',(48,312)),((344,286),(0,-1),(1,0),'Б',(351,312)),
       ((54,342),(0,-1),(-1,0),'В',(56,383)),((344,342),(0,-1),(1,0),'В',(351,367))]
def trace(s,tip,d,o,lab,pos):
 x,y=tip;dx,dy=d;ox,oy=o;s.line((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
 s.line((x-15*dx,y-15*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*pos,lab,7)
# Real inner-radius arrow tips on native exact analytic curves.
q=1/math.sqrt(2)
RADS=[(A((-85,5)),6,(-q,q),23,13,'R3'),(B((0,6)),8,(-q,q),28,18,'R4'),(B((120,7)),10,(q,q),25,-20,'R5')]
def radial(s,center,r,unit,lead,shelf,label,mut=None):
 tip=(center[0]+r*unit[0],center[1]+r*unit[1]);bend=(tip[0]-lead*unit[0],tip[1]-lead*unit[1])
 if mut=='wrong_radius_address':bend=(bend[0]+4,bend[1])
 end=(bend[0]+shelf,bend[1]);s.leader(tip,bend,end,label)
NOTES=['1. Толщина всех участков постоянная.',
       '2. Все три угла между днищем',
       '    и стенками 90°.',
       '3. Углы открытые, стенки раздельные.',
       '    Размеры заданы после формования.',
       '4. Материал, допуски, шероховатость',
       '    и технология не заданы.',
       '5. Развертка не назначена.',
       '6. Учебная КД. Не для производства.']
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
 s.rect(20,5,836,589,.6)
 f,t,l,a,b,c=actual(str(Path(step).resolve()),sha(step))
 for g,fn in [(f,F),(t,T),(l,L)]:outline(s,g,fn)
 section(s,a,A,'A',mut);section(s,b,B,'B',mut);section(s,c,C,'C',mut,removed=True)
 s.text(665,23,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(675,177,'Б–Б',7);s.text(665,322,'В–В',7)
 for tip,d,o,lab,pos in MARKS:
  dd=tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d
  trace(s,tip,dd,o,lab,pos)
 for i,(x,y,z,a0,b0,w) in enumerate(HD):s.hd(x,y,z,a0,b0,'99' if mut=='dim'+str(i) else w)
 for i,(x,y,z,a0,b0,w) in enumerate(VD):s.vd(x,y,z,a0,b0,'99' if mut=='vd'+str(i) else w)
 for i,row in enumerate(RADS):radial(s,*row[:-1],('R9' if mut=='rad'+str(i) else row[-1]),mut)
 # Thickness is too small for inner arrowheads at 2:1, so outside arrows.
 x=535;s.line((550,396),(533,396),.3);s.line((550,400),(533,400),.3)
 s.line((x,389),(x,407),.3);s.arrow(x,396,0,1);s.arrow(x,400,0,-1)
 s.line((535,398),(515,398),.3);s.text(523,396.5,'3' if mut=='wrong_thickness' else '2',3.5)
 # identify three partial walls by actual free-end contour. Addresses only.
 for tip,bend,end,label in [((200,186),(205,176),(228,176),'П1'),((332,265),(351,254),(375,254),'П2'),((66,267),(86,255),(111,255),'П3')]:
  s.leader(tip,bend,end,'П0' if mut=='wrong_address' else label)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 540,451+i*6.5,w if mut!='wrong_TT' or i!=2 else '    и стенками 85°.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0298.step',ROOT/'SPURV-0298.pdf')
