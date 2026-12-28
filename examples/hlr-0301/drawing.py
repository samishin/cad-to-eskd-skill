"""One A0 sheet, actual HLR, three true full sections, actual normal view."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,views,read,sha,closed_loops,N
from sheet_style import S,U,CAP
from form1_layout import form1
from reportlab.pdfbase import pdfmetrics
F=lambda q:(85+2*q[0],188-2*q[1])
T=lambda q:(85+2*q[0],480-2*q[1])
L=lambda q:(470+2*(q[0]+140),188-2*q[1])
A=lambda q:(855+2*q[0],188-2*q[1])
B=lambda q:(510+2*(q[0]+80),480-2*q[1])
C=lambda q:(510+2*(q[0]+90),705-2*q[1])
D=lambda q:(855+2*q[0],490-2*q[1])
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
  for k in range(0,2035,5):s.line((k,0),(k-841,841),.3)
  s.c.restoreState()
 if mut==name+'_removed_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,tip,d,o,lab,pos):
 x,y=tip;dx,dy=d;ox,oy=o;s.line((x+2.5*ox,y+2.5*oy),(x-5.5*ox,y-5.5*oy),.8)
 s.line((x-15*dx,y-15*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*pos,lab,7)
def viewarrow(s,tip,d,label,pos,mut=None):
 dx,dy=d;n=5.5;half=n*math.tan(math.radians(17.5/2));x,y=tip
 tail=(x-19.5*dx,y-19.5*dy);base=(x-n*dx,y-n*dy)
 s.line(tail,tip,.3);s.poly([tip,(base[0]-half*dy,base[1]+half*dx),(base[0]+half*dy,base[1]-half*dx)],fill=1)
 s.text(*pos,label,7)
def cross(s,c,r,ry=None):
 x,y=c;ry=r if ry is None else ry
 s.center((x-r-3,y),(x+r+3,y),anchors=[c]);s.center((x,y-ry-3),(x,y+ry+3),anchors=[c])
HD=[(85,325,226,188,188,'120'),(105,189,97,118,118,'42'),(85,105,210,188,158,'10'),
    (534,598,101,138,138,'32'),(510,566,215,188,138,'28'),(710,750,215,138,188,'20'),
    (85,145,510,480,370,'30'),(630,690,729,685,685,'30'),(510,570,512,456,456,'30')]
VD=[(45,88,188,85,85,'50'),(208,108,168,179,179,'30'),(65,168,188,115,85,'10'),(190,64,88,167,167,'12'),
    (522,112,164,566,566,'26'),(633,138,188,566,633,'25'),(770,138,188,710,750,'25'),
    (34,320,480,85,85,'80'),(54,370,480,145,85,'55'),(70,300,320,125,85,'10'),
    (390,436,480,325,325,'22'),(1170,144,188,1095,1095,'22')]
MARKS=[((73,436),(0,-1),(-1,0),'А',(72,461)),((377,436),(0,-1),(1,0),'А',(376,461)),
       ((269,308),(1,0),(0,-1),'Б',(247,299)),((269,492),(1,0),(0,1),'Б',(247,503)),
       ((135,288),(1,0),(0,-1),'Д',(113,278)),((135,492),(1,0),(0,1),'Д',(104,494))]
q=1/math.sqrt(2);co,si=N[0],N[2]
AX0=A((120,22));AX1=A((120+18*co,22+18*si))
DC=D((22,-120*si+22*co))
RAD=(F((15,35)),10,(-q,-q),25,25,'R5')
DIAM=[(T((30,55)),22,(q,-q),27,28,'⌀22'),(L((-20,25)),22,(q,-q),23,28,'⌀22'),(DC,18,(q,-q),24,30,'⌀18')]
# roughness symbols are method-unspecified, 60°, h3.5/H7, horizontal shelf.
def rough(s,tip,value):
 x,y=tip;h=3.5;H=7.;a=(x-h/math.sqrt(3),y-h);b=(x+H/math.sqrt(3),y-H)
 s.line(a,tip,.3);s.line(tip,b,.3);s.line(b,(x+24,y-H),.3);s.text(x+5,y-2.7,'Ra '+value,3.5,False)
NOTES=['1. К1 — открытая передняя полость.',
       '    Четыре угла R5.',
       '2. К2 — открытая задняя полость.',
       '    Контур — эллипс 32×26.',
       '3. К1 и К2 не сообщаются.',
       '4. Ra 3,2 и Ra 1,6 — учебные',
       '    требования к указанным торцам.',
       '    Прочие поверхности не нормированы.',
       '5. Материал, допуски и технология',
       '    не заданы. Способ получения не задан.',
       '6. Учебная КД. Не для производства.']
def radial(s,center,r,unit,lead,shelf,label,mut=None):
 tip=(center[0]+r*unit[0],center[1]+r*unit[1]);bend=(tip[0]-lead*unit[0],tip[1]-lead*unit[1]);end=(bend[0]+shelf,bend[1]);s.leader(tip,bend,end,label)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=1189,841;s.c.setPageSize((1189*U,841*U));s.c.setTitle(R['designation']+' - '+R['name'])
 s.rect(20,5,1184,836,.6)
 f,t,l,a,b,d,c=actual(str(Path(step).resolve()),sha(step))
 for g,fn in [(f,F),(t,T),(l,L),(d,D)]:outline(s,g,fn)
 section(s,a,A,'A',mut);section(s,b,B,'B',mut);section(s,c,C,'C',mut)
 for p,lab in [((625,38),'В'),((995,38),'А–А'),((590,304),'Б–Б'),((600,544),'Д–Д'),((945,360),'Г')]:s.text(*p,lab if mut!='wrong_label' else 'Е',7)
 for tip,dr,o,lab,pos in MARKS:mark(s,tip,tuple(-v for v in dr) if mut=='reverse_A' and lab=='А' else dr,o,lab,pos)
 viewarrow(s,(320,304),(0,1),'В',(332,294))
 viewarrow(s,(369,126),(-co,si),'Г',(398,115))
 # Actual center marks at circles and ellipse, short long/short patterns.
 s.center((315,436),(370,436),anchors=[(325,436)])
 for cc,r,ry in [(T((30,55)),22,22),(L((-20,25)),22,22),(L((-92,25)),32,26),(DC,18,18)]:cross(s,cc,r,ry)
 for i,(x,y,z,a0,b0,w) in enumerate(HD):s.hd(x,y,z,a0,b0,'99' if mut=='dim'+str(i) else w)
 for i,(x,y,z,a0,b0,w) in enumerate(VD):s.vd(x,y,z,a0,b0,'99' if mut=='vd'+str(i) else w)
 s.text(148,145,'К1',5);s.text(552,151,'К2',5)
 radial(s,*RAD[:-1],('R6' if mut=='wrong_radius' else RAD[-1]),mut)
 for i,(center,r,unit,lead,shelf,label) in enumerate(DIAM):
  tip=(center[0]+r*unit[0],center[1]+r*unit[1]);bend=(tip[0]+lead*unit[0],tip[1]+lead*unit[1]);end=(bend[0]+shelf,bend[1]);s.leader(tip,bend,end,'⌀99' if mut=='diam'+str(i) else label)
 # Inclined boss actual axis in axial cut; two endpoints projected.
 p0,p1=AX0,AX1;u=(co,-si);v=(si,co)
 s.center((p0[0]-8*u[0],p0[1]-8*u[1]),(p1[0]+10*u[0],p1[1]+10*u[1]),anchors=[p0,p1])
 # 18 along axis: thin parallel dimension, extensions normal to axis.
 p2=(p0[0]+35*v[0],p0[1]+35*v[1]);p3=(p1[0]+35*v[0],p1[1]+35*v[1])
 for p,z in [(p0,p2),(p1,p3)]:s.line(p,(z[0]+2*v[0],z[1]+2*v[1]),.3)
 s.line(p2,p3,.3);s.arrow(*p2,-co,si);s.arrow(*p3,co,-si)
 s.c.saveState();s.c.translate(*s.p((p2[0]+p3[0])/2-1.6*v[0],(p2[1]+p3[1])/2-1.6*v[1]));s.c.rotate(20);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'19' if mut=='wrong_axial' else '18');s.c.restoreState()
 # actual angle at base center: angular arc against horizontal reference and axis.
 rad=65;end=(p0[0]+rad*co,p0[1]-rad*si);start=(p0[0]+rad,p0[1])
 s.line((p1[0]+10*co,p1[1]-10*si),(p0[0]+68*co,p0[1]-68*si),.3);s.arc(*p0,rad,0,20,.3)
 s.arrow(*start,0,1);s.arrow(*end,-si,-co);s.text(1168,132,'25°' if mut=='wrong_angle' else '20°',3.5)
 # Rear end Ra direct to actual contour, separate horizontal shelf.
 if mut!='missing_ra':
  rough(s,(106,300),'1,6' if mut=='swap_ra' else '3,2')
  tip=(p1[0]-3*si,p1[1]-3*co);bend=(1146,90);st=(1150,90)
  s.line(tip,bend,.3);s.line(bend,st,.3)
  dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
  rough(s,st,'3,2' if mut=='swap_ra' else '1,6')
 for tip,bend,end,label in [((145,348),(132,332),(105,332),'П1'),((688,138),(667,119),(642,119),'П2'),((DC[0]+18,DC[1]),(DC[0]+36,DC[1]+19),(DC[0]+60,DC[1]+19),'П3')]:s.leader(tip,bend,end,'П0' if mut=='wrong_address' else label)
 for i,w in enumerate(NOTES):s.text(1066 if mut!='old_TT_position' else 540,699+i*6.5,w,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А0',revision='01',mass_display='',audit_mutation=mut)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0301.step',ROOT/'SPURV-0301.pdf')
