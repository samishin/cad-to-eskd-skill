"""One real A1, first-angle views, two successive auxiliary views, two actual full cuts."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,read,views,closed_loops,N0,X0,NA,NB,YB
from analytic import A,U,EA,B,W,dot,cross,sub,add,mul
from check_model import sha
from sheet_style import S,U as MM
from form1_layout import form1
from centerlines import draw_center
F=lambda q:(185+q[0],245-q[1])
T=lambda q:(185+q[0],365-q[1])
L=lambda q:(380+q[0],245-q[1])
RVIEW=lambda q:(45+q[0],245-q[1])
BOT=lambda q:(185+q[0],65-q[1])
I=lambda q:(65+q[0],500-q[1])
AUX=lambda q:(305+q[0],452-q[1])
SA=lambda q:(560+2*q[1],32+2*q[0])
SB=lambda q:(500+2*(W[1]*q[0]+YB[1]*q[1]),470-2*(W[2]*q[0]+YB[2]*q[1]))
MAP={'F':F,'T':T,'L':L,'R':RVIEW,'bottom':BOT,'inter':I,'aux':AUX,'A':SA,'B':SB}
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
  for k in range(0,1440,3):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_section_only':
  for l in loops:
   for p,q in zip(l,l[1:]):s.line(fn(p),fn(q),.6)
 else:outline(s,g['full'],fn)
def xy(c,v,t):return (c[0]+v[0]*t,c[1]+v[1]*t)
def direction(s,tip,d,lab,pos,slicer=None):
 # Fig14 GOST2.305: actual 5.2 paper mm head length, 17.5 deg, shaft beyond head >=5mm.
 base=xy(tip,d,-5.2);e=(-d[1],d[0]);w=5.2*math.tan(math.radians(17.5/2))
 s.line(xy(tip,d,-16),tip,.6)
 s.poly([tip,xy(base,e,w),xy(base,e,-w)],fill=1)
 if slicer:s.line(xy(tip,slicer,2.5),xy(tip,slicer,-5.5),.8)
 s.text(*pos,lab,7)
# Additional V on T: sight arrow -N0; G on V: sight along U; then G uses rotated frame EA.
VIEW_MARKS=[((292,373),(-N0[0],N0[1]),'В',(304,384),None),
            ((48,498),(dot(U,X0),-U[2]),'Г',(35,493),None)]
# True cut traces on auxiliary G and T. A plane is edge-on on G because U lies in it.
TRACE_A_Y=452+dot(NA,A)
CUT_MARKS=[((244,TRACE_A_Y),(0,-1),'А',(238,TRACE_A_Y+21),(-1,0)),
           ((374,TRACE_A_Y),(0,-1),'А',(380,TRACE_A_Y+21),(1,0)),
           ((249,274),(-1,0),'Б',(272,277),(0,-1)),
           ((249,376),(-1,0),'Б',(264,390),(0,1))]
HD=[(185,275,265,245,245,'90'),(185,213,157,145,145,'28')]
VD=[(162,285,365,185,185,'80'),(170,177,245,185,185,'68'),(169,129,145,185,185,'16'),(287,233,245,300,300,'12')]
# In true cut A: station axis is vertical on sheet, center X = 560+2*EA.A.
CAX=560+2*dot(EA,A); AY0=32+2*dot(U,A)
AD=[(CAX-20,CAX+20,AY0+13,'⌀20'),(CAX-12,CAX+12,AY0+100,'⌀12')]
ASTEP=(696,AY0,AY0+36,CAX+20,CAX+20,'18')
B0=(526,334); BW=(W[1],-W[2]); BR=(YB[1],-YB[2])
B1=xy(B0,BW,32)
# Depth line inside true cavity, offset normal -4.5mm. Diameter uses true normal span at t=6 via a radial leader.
BDD=(B0,B1,xy(B0,BR,-2.0),xy(B1,BR,-2.0),'16')
BDTIP=xy(xy(B0,BW,12),BR,10);BDLEAD=(BDTIP,(570,317),(607,317),'⌀10')
LC=(358,225);RC=(97,195);TC=(249,352)
LEADS=[(LC,(400,207),(430,207),'К1 вход'),(RC,(135,184),(160,184),'К1 выход'),(TC,(287,327),(316,327),'К2')]
TABLE=[('Адрес','X','Y','Z'),('К1 вход','0','22','20'),('К1 выход','90','52','50'),('К2 вход','64','13','68')]
NOTES=['1. Координаты центров — в мм.', '    Начало: левый передний', '    нижний угол корпуса.', '2. Ось К2: ΔY:ΔZ = 1:−3.', '    Дно перпендикулярно оси.', '3. К1 и К2 не сообщаются.', '4. Материал, допуски, посадки,', '    шероховатость и технология', '    не заданы.', '5. Учебная КД. Не для производства.']
# Font has no Greek delta/minus; transliterate with ordinary sign.
NOTES[3]='2. Ось К2: dY:dZ = 1:-3.'
NOTES.insert(3,'    X вправо, Y вглубь, Z вверх.')
def mark_center(s,c,rx,ry):
 draw_center(s,(c[0]-rx,c[1]),(c[0]+rx,c[1]),anchors=(c,),width=.3)
 draw_center(s,(c[0],c[1]-ry),(c[0],c[1]+ry),anchors=(c,),width=.3)
def rotate_g(s,x,y):
 # GOST 2.305 §9.15 Fig67: min 5 mm circle, chevron at left.
 s.circle(x,y,3,.6);s.line((x-4.1,y-1.3),(x-3,y),.6);s.line((x-3,y),(x-1.7,y-1.3),.6)
def center_leader(s,tip,bend,end,label):
 s.line(tip,bend,.3);s.line(bend,end,.3)
 # Center-coordinate leader leaves the actual axis: no dot or arrow per GOST R2.316-2023 §5.5.
 s.text((bend[0]+end[0])/2,bend[1]-1.5,label,3.5)
def arbitrary_dim(s,a,b,p,q,label):
 v=sub(q,p);v=mul(v,1/math.hypot(*v))
 s.line(a,p,.3);s.line(b,q,.3);s.line(p,q,.3)
 s.arrow(*p,*mul(v,-1));s.arrow(*q,*v)
 mid=mul(add(p,q),.5);n=(-v[1],v[0]);at=xy(mid,n,1.6)
 s.c.saveState();s.c.translate(*s.p(*at));s.c.rotate(-math.degrees(math.atan2(v[1],v[0]))+180)
 from sheet_style import CAP
 s.c.setFont('Drawing',3.5*MM/CAP);s.c.drawCentredString(0,0,label);s.c.restoreState()
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*MM,594*MM));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for name in ('F','T','L','R','bottom','inter','aux'):
  g=gs['inter'] if name=='aux' and mut=='wrong_aux' else gs[name]
  if name=='aux' and mut=='uncorrected_aux':
   from section_geometry import hlr
   g=hlr(read(step),tuple(-v for v in U),EA)
  outline(s,g,MAP[name])
 for name in ('A','B'):
  fn=MAP[name] if mut!='wrong_A_scale' or name!='A' else lambda q:(560+3*q[1],32+3*q[0])
  section(s,gs[name],fn,name,mut)
 for p,lab in [((124,424),'В'),((300,397),'Г'),((560,20),'А–А (2:1)'),((583,308),'Б–Б (2:1)')]:
  s.text(*p,lab,7)
 if mut!='no_rotation':rotate_g(s,312,395)
 for tip,d,lab,pos,sl in VIEW_MARKS+CUT_MARKS:
  direction(s,tip,tuple(-v for v in d) if mut=='wrong_cut_direction' and lab=='А' else d,lab,pos,sl)
 for c,rx,ry in ((LC,14,14),(RC,9,9),(TC,9,9),(AUX((dot(EA,A),-dot(NA,A))),14,14)):
  mark_center(s,c,rx,ry)
 for i,(l,r,y,ya,yb,label) in enumerate(HD):s.hd(l,r,y,ya,yb,'99' if mut==f'hd{i}' else label)
 for i,(x,a,b,xa,xb,label) in enumerate(VD):s.vd(x,a,b,xa,xb,'99' if mut==f'vd{i}' else label)
 # Center line split only through dimension glyph boxes.
 draw_center(s,(CAX,AY0-8),(CAX,32+2*(dot(U,A)+90/U[0])+8),width=.3,break_boxes=tuple((CAX-8,y-7,CAX+8,y-.5) for _,_,y,_ in AD))
 for i,(l,r,y,label) in enumerate(AD):
  s.line((l,y),(r,y),.3);s.arrow(l,y,-1,0);s.arrow(r,y,1,0);s.dtext((l+r)/2,y-1.6,'⌀99' if mut==f'ad{i}' else label)
 s.vd(*ASTEP[:-1],'19' if mut=='wrong_step_depth' else ASTEP[-1])
 a,b,p,q0,label=BDD;arbitrary_dim(s,a,b,p,q0,'15' if mut=='wrong_blind_depth' else label)
 # Real B axis extends past normal floor; avoid dimension text since parallel and offset.
 draw_center(s,xy(B0,BW,-6),xy(B1,BW,7),width=.3)
 s.leader(*BDLEAD[:-1],'⌀11' if mut=='wrong_blind_diameter' else BDLEAD[-1])
 for i,(tip,bend,end,label) in enumerate(LEADS):center_leader(s,tip,bend,end,'К2' if mut=='wrong_address' and i==0 else label)
 cols=[390,438,486,534,582];y0=520;dy=12
 for i in range(5):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.3)
 for x in cols:s.line((x,y0),(x,y0+4*dy),.3)
 for i,row in enumerate(TABLE):
  for j,w in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,'23' if mut=='wrong_coord' and (i,j)==(1,2) else w,3.5)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 600,451+i*6.5,w,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='1:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0353.step',ROOT/'SPURV-0353.pdf')
