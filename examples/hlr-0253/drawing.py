"""New revision 02: actual CAD orthogonal views, cut material, addresses and paper symbols."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read,sha,closed_loops
from sheet_style import S,U
from form1_layout import form1
F=lambda q:(90+2*q[0],165-2*q[1])
T=lambda q:(90+2*q[0],390-2*q[1])
A=lambda q:(500+2*q[0],165-2*q[1])
B=lambda q:(530+2*q[0],365-2*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)<1e-8:continue
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen:s.line(p,q,.6);seen.add(k)
def section(s,g,fn,mut,name):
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
 if mut=='void_hatch' and name=='A':
  s.c.saveState();p=s.c.beginPath();p.rect(*s.p(535,115),46*U,35*U);s.c.clipPath(p,stroke=0,fill=0)
  for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_removed_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,tip,d,lab,pos):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*pos,lab,7)
def radius(s,center,r,unit,leader_distance,end_offset,label,mut=None):
 tip=(center[0]+r*unit[0],center[1]+r*unit[1]);bend=(tip[0]+leader_distance*unit[0],tip[1]+leader_distance*unit[1])
 if mut=='wrong_radius_address':bend=(bend[0]+3,bend[1])
 end=(bend[0]+end_offset,bend[1]);s.leader(tip,bend,end,label)
def rough(s,tip,value,mut=None):
 x,y=tip;h=3.5;H=7.
 if mut=='old_ra_geometry':h,H=4.,7.8
 # Method unspecified; parameter text and shelf. No process bar at the point.
 a=(x-h/math.sqrt(3),y-h);b=(x+H/math.sqrt(3),y-H)
 s.line(a,tip,.3);s.line(tip,b,.3);s.line(b,(x+24,y-H),.3);s.text(x+5,y-2.7,'Ra '+value,3.5,False)
def flatness(s,mut=None):
 x,y=650,188.5;h=3.5;w1=11.2;w2=14
 s.rect(x,y,x+w1+w2,y+2*h,.3);s.line((x+w1,y),(x+w1,y+2*h),.3)
 a=1.6*h;d=h/math.sqrt(3);h2=h
 if mut=='old_flatness_symbol':a=3.3;d=1.5;h2=3
 x0=x+(w1-a-d)/2;yb=y+h+h2/2;yt=y+h-h2/2
 if mut!='missing_flatness_symbol':s.poly([(x0,yb),(x0+a,yb),(x0+a+d,yt),(x0+d,yt)],.3)
 s.text(x+w1+w2/2,y+5.25,'0,1' if mut!='wrong_flatness' else '0,2',3.5)
 tip=(610,165) if mut!='wrong_flatness_address' else (610,133)
 bend=(610,192);s.line((x,y+3.5),bend,.3);s.line(bend,tip,.3);s.arrow(*tip,0,-1)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']+' - 02')
 s.rect(20,5,836,589,.6)
 f,t,a,b=actual(str(Path(step).resolve()),sha(step));outline(s,f,F);outline(s,t,T);section(s,a,A,mut,'A');section(s,b,B,mut,'B')
 s.text(612,55,'А–А' if mut!='wrong_cut_label' else 'Б–Б',7);s.text(602,253,'Б–Б',7)
 for tip,pos in [((65,318),(65,334)),((354,318),(354,334))]:mark(s,tip,(0,-1) if mut!='reverse_A' else (0,1),'А',pos)
 for tip,pos in [((150,235),(165,236)),((150,401),(165,402))]:mark(s,tip,(-1,0) if mut!='reverse_B' else (1,0),'Б',pos)
 # Front: overall envelope, actual rounded window width/height and offsets.
 s.hd(90,314,35,69,69,'112' if mut!='wrong_length' else '113')
 s.vd(35,69,165,90,90,'48')
 s.hd(90,126,193,165,103,'18' if mut!='wrong_window_x' else '19')
 s.hd(126,174,193,103,103,'24' if mut!='wrong_window_width' else '23')
 s.vd(57,89,117,150,150,'14' if mut!='wrong_window_height' else '15')
 s.vd(57,117,165,150,90,'24' if mut!='wrong_window_z' else '25')
 q=1/math.sqrt(2)
 radius(s,F((39,35)),6,(q,-q),18,36,'R3' if mut!='wrong_window_R' else 'R2',mut)
 s.text(150,106,'П1' if mut!='wrong_window_address' else 'П2',5)
 # Top: independent dimension chain. Last right wall derived, not redundantly dimensioned.
 s.vd(38,246,390,90,90,'72' if mut!='wrong_width' else '73')
 s.hd(90,114,418,390,340,'12' if mut!='wrong_left_x' else '13')
 s.hd(114,188,418,340,340,'37' if mut!='wrong_left_width' else '38')
 s.hd(188,212,418,340,330,'12' if mut!='wrong_partition' else '11')
 s.hd(212,290,418,330,330,'39' if mut!='wrong_right_width' else '40')
 s.vd(77,272,364,151,151,'46' if mut!='wrong_left_length' else '47')
 s.vd(77,364,390,151,90,'13' if mut!='wrong_left_y' else '14')
 s.vd(340,280,356,251,251,'38' if mut!='wrong_right_length' else '39')
 s.vd(340,356,390,251,314,'17' if mut!='wrong_right_y' else '18')
 radius(s,T((16,55)),8,(-q,-q),-29,27,'R4' if mut!='wrong_left_R' else 'R5',mut)
 radius(s,T((94,49)),12,(q,-q),-26,-28,'R6' if mut!='wrong_right_R' else 'R5',mut)
 s.text(151,333,'К1',5);s.text(251,333,'К2',5)
 # True depth dimensions from actual top and floor edges on A-A.
 s.vd(478,69,133,500,524,'32' if mut!='wrong_left_depth' else '31')
 s.vd(746,69,119,724,700,'25' if mut!='wrong_right_depth' else '24')
 if mut!='missing_Ra':
  rough(s,(555,133),'1,6' if mut=='swap_Ra' else '3,2',mut)
  rough(s,(650,119),'3,2' if mut=='swap_Ra' else '1,6',mut)
 if mut=='general_Ra':rough(s,(760,30),'6,3')
 flatness(s,mut)
 notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,1 мм.','2. К1 — левая полость; К2 — правая полость.','    П1 — окно, сообщается только с К1.','3. R3, R4, R6 — радиусы четырех углов','    каждого обозначенного контура.','4. Допуски и Ra учебные.','    Шероховатость прочих поверхностей','    не нормирована.','5. Материал, назначение и технология','    не заданы.','6. Учебная геометрия. Не для производства.']
 if mut=='wrong_TT':notes[3]='    П1 — окно, сообщается только с К2.'
 for i,line in enumerate(notes):s.text(430 if mut=='old_TT_position' else 718,457+i*6.5,line,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='02',mass_display='',audit_mutation=mut)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0253.step',ROOT/'SPURV-0253.pdf')
