"""One A1, real front/plan and three actual full cuts through different bottom shapes."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops
from sheet_style import S,U
from form1_layout import form1
from centerlines import draw_center
F=lambda q:(90+2*q[0],130-2*q[1])
T=lambda q:(90+2*q[0],360-2*q[1])
A=lambda q:(490+2*q[0],130-2*q[1])
B=lambda q:(490+2*q[0],260-2*q[1])
C=lambda q:(490+2*q[0],390-2*q[1])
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
def add(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t)
MARKS=[((78,312),(0,-1),(-1,0),'А',(72,333)),((342,312),(0,-1),(1,0),'А',(348,333)),
       ((78,280),(0,-1),(-1,0),'Б',(72,301)),((342,280),(0,-1),(1,0),'Б',(348,301)),
       ((78,240),(0,-1),(-1,0),'В',(72,261)),((342,240),(0,-1),(1,0),'В',(348,261))]
def mark(s,p,d,o,lab,pos):
 s.line(add(p,o,2.5),add(p,o,-5.5),.8);s.line(add(p,d,-15),p,.3)
 # Cut direction only: explicit project style derived from Fig14; dimension arrows unchanged.
 h=5.5;w=h*math.tan(math.radians(17.5/2));b=add(p,d,-h);o0=(-d[1],d[0]);s.poly([p,add(b,o0,w),add(b,o0,-w)],fill=1);s.text(*pos,lab,7)
AXES=[((90,312),(159,312),((138,312),),()),((138,291),(138,333),((138,312),),()),
      ((199,280),(241,280),((220,280),),()),((220,259),(220,301),((220,280),),()),
      ((261,240),(303,240),((282,240),),()),((282,219),(282,261),((282,240),),()),
      ((538,60),(538,96),(),()),((620,190),(620,239),(),((615,209,625,218),)),((682,320),(682,372),(),())]
HD=[(90,330,390,360,360,'120'),
    (522,554,53,76,76,'⌀16'),(604,636,183,196,196,'⌀16'),(666,698,313,326,326,'⌀16')]
VD=[(45,200,360,90,90,'80'),(55,66,130,90,90,'32'),(65,304,320,90,90,'8'),
    (548,66,90,554,554,'12'),(470,66,76,554,490,'5'),(628,196,216,636,636,'10'),
    (750,196,232,730,620,'18*'),(690,326,350,698,698,'12'),(750,326,366,730,682,'20*')]
LEADS=[(T((32,24)),(172,334),(194,334),'О1'),(T((73,40)),(247,303),(269,303),'О2'),(T((104,60)),(313,220),(332,220),'О3'),
       (T((5,28)),(108,292),(125,292),'К')]
q=1/math.sqrt(2);SPHERE=(C((96+8*q,20-8*q)),(735,403),(790,403),'Сфера R8')
CONE_CENTER=(620,232);CONE_R=12
TABLE=[('Отв.','X','Y'),('О1','24','24'),('О2','65','40'),('О3','96','60')]
NOTES=['1. * Размеры для справок.',
       '2. Карман К симметричен относительно',
       '    оси О1 по Y, сообщается только с О1.',
       '3. Дно О1 плоское, О2 коническое,',
       '    О3 сферическое. Отверстия глухие.',
       '4. Материал, допуски, шероховатость',
       '    и технология не заданы.',
       '5. Учебная КД. Не для производства.']
def angular(s,mut):
 def ray(a):
  t=math.radians(a);return (CONE_CENTER[0]+CONE_R*math.cos(t),CONE_CENTER[1]-CONE_R*math.sin(t))
 s.arc(*CONE_CENTER,CONE_R,45,90,.3)
 s.arrow(*ray(45),q,q);s.arrow(*ray(135),-q,q)
 s.text(CONE_CENTER[0],215,'80°' if mut=='wrong_cone_angle' else '90°',3.5)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 f,t,a,b,c=actual(str(Path(step).resolve()),sha(step));outline(s,f,F);outline(s,t,T)
 for g,fn,name in [(a,A,'A'),(b,B,'B'),(c,C,'C')]:section(s,g,(lambda q:(490+3*q[0],260-3*q[1])) if name=='B' and mut=='wrong_B_scale' else fn,name,mut)
 for p,lab in [((610,35),'А–А'),((610,165),'Б–Б'),((610,295),'В–В')]:s.text(*p,lab if mut!='wrong_label' else 'Г–Г',7)
 for p,q0,anchors,breaks in AXES:
  if mut!='missing_axes':draw_center(s,p,q0,anchors=anchors,width=.3,break_boxes=breaks)
 for p,d,o,lab,pos in MARKS:mark(s,p,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,((75 if pos[0]<100 else 345),pos[1]) if mut=='old_cut_labels' else pos)
 for i,(x,y,z,a0,b0,w) in enumerate(HD):s.hd(x,y,z,a0,b0,'99' if mut=='hd'+str(i) else w)
 for i,(x,y,z,a0,b0,w) in enumerate(VD):s.vd(x,y,z,a0,b0,'99' if mut=='vd'+str(i) else w)
 for i,(p,q0,r,lab) in enumerate(LEADS):s.leader(p,q0,r,'О2' if i==0 and mut=='swap_hole_address' else 'О1' if i==1 and mut=='swap_hole_address' else lab)
 angular(s,mut)
 s.leader(*SPHERE[:-1],'R6' if mut=='wrong_sphere_radius' else SPHERE[-1])
 cols=[90,135,180,225];y0=433;dy=12
 s.text(cols[0],424,'Координаты центров отверстий, мм',5,False)
 for i in range(5):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.3)
 for x in cols:s.line((x,y0),(x,y0+4*dy),.3)
 for i,row in enumerate(TABLE):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,'64' if mut=='wrong_coordinate' and (i,j)==(2,1) else tx,3.5)
 s.text(90,492,'Начало — левый передний нижний угол плиты.',3.5,False)
 s.text(90,500,'X вправо, Y вверх на виде сверху; Z вверх.',3.5,False)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 540,451+i*6.5,w if mut!='wrong_connectivity' or i!=2 else '    оси О1 по Y, сообщается с О2.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0345.step',ROOT/'SPURV-0345.pdf')
