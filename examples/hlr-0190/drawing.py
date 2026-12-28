import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from centerlines import center_segments
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
def F(p):return (45+2*p[0],110-2*p[1])
def T(p):return (45+2*p[0],240-2*p[1])
def A(p):return (335+2.5*p[0],105-2.5*p[1])
def B(p):return (264+2*p[0],244-2*p[1])
def G(p):return (470+2.5*p[0],239-2.5*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 for l in g['smooth']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.22)
def hatch(s,g,fn,skip=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if not skip:
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0190','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d):
 x,y=p;dx,dy=d;s.line((x+3*dy,y-3*dx),(x-3*dy,y+3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def rough_lead(s,tip,bend,ra):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
theta=math.radians(12);co=math.cos(theta);si=math.sin(theta);tan=math.tan(theta)
def cy(x):return -6+x*tan
def diam(s,x,t):
 p=A((x-6*si,cy(x)+6*co));q=A((x+6*si,cy(x)-6*co));dx,dy=q[0]-p[0],q[1]-p[1];m=math.hypot(dx,dy);dx/=m;dy/=m
 s.line(p,q,.22);s.arrow(*p,-dx,-dy);s.arrow(*q,dx,dy)
 s.c.saveState();s.c.translate(*s.p((p[0]+q[0])/2-1.6*dy,(p[1]+q[1])/2+1.6*dx));s.c.rotate(math.degrees(math.atan2(dy,-dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def bore_center(s,mutation=None):
 # ГОСТ 2.307-2011 5.31: do not paint the bore axis through its rotated dimension.
 # Preserve the anchored dash phase; clip strokes only within a 7 mm clearance
 # interval along the axis around the existing 3.5 mm dimension lettering.
 a,b=A((-3,cy(-3))),A((66,cy(66)))
 anchors=[A((0,cy(0))),A((64,cy(64))),A((6/tan,0))]
 if mutation=='axis_over_dimension':
  s.center(a,b,anchors=anchors);return
 c=A((12,cy(12)))
 def along(p):return (p[0]-c[0])*co-(p[1]-c[1])*si
 def point(t):return (c[0]+t*co,c[1]-t*si)
 for p,q in center_segments(a,b,anchors=anchors):
  lo,hi=sorted((along(p),along(q)))
  for l,r in ((lo,min(hi,-6.0)),(max(lo,1.0),hi)):
   if r-l>1e-7:s.line(point(l),point(r),.2)
def slope_angle(s,o,t,mut=None):
 x,y=o;r=135;u=theta
 if mut=='wrong_angle_arc':u=math.radians(15)
 s.line((500,y),(x+r+5,y),.22);s.line(A((66,cy(66))),(x+(r+5)*math.cos(u),y-(r+5)*math.sin(u)),.22)
 s.arc(x,y,r,0,math.degrees(u),.22);s.arrow(x+r,y,0,1);s.arrow(x+r*math.cos(u),y-r*math.sin(u),-math.sin(u),-math.cos(u));s.text(x+r+16,y-13,t,3.5)
_cache=None
TT=[(313,'1. X от левого торца, ось наружных цилиндров — О.'),(321,'2. Ось отверстия лежит в плоскости А-А.'),(329,'3. Наклон 12° от +X в сторону +Y на разрезе А-А.'),(337,'4. Смещение входа от О к -Y; выход определяется наклоном.'),(345,'5. Ra 1,6 — поверхность отверстия; Ra 3,2 — цилиндр ⌀44.'),(353,'6. Неуказанные ±0,2 мм, углы ±1°. Учебное задание. Не для производства.')]
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0190 - Втулка с наклонным отверстием');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T)
 afn=(lambda p:(335+3*p[0],105-3*p[1])) if mutation=='scale3_A' else A
 outline(s,a['full'],afn);hatch(s,a,afn,mutation=='omit_A_hatch');hatch(s,b,B,mutation=='omit_B_hatch')
 if mutation=='B_full_view':outline(s,b['full'],B)
 outline(s,g,G)
 scaled_heading(s,380,32,'А-А',w('scale_label','(2,5:1)','(3:1)'));s.text(264,187,w('wrong_B','Б-Б','В-В'),7);scaled_heading(s,470,174,'В','(2,5:1)')
 s.hd(45,173,25,62,70,w('length_dim','64±0,2','65±0,2'))
 s.hd(45,65,42,62,60,w('flange_length','10±0,1','11±0,1'))
 s.vd(30,60,160,47,47,w('flange_d','⌀50±0,1','⌀51±0,1'))
 s.vd(188,66,154,169,169,w('body_d','⌀44±0,1','⌀45±0,1'))
 s.leader(F((.5,-24.5)),(34,174),(65,174),w('chamfer_left','1±0,1×45°','2±0,1×45°'))
 s.leader(F((63,-21)),(178,172),(215,172),w('chamfer_right','2±0,1×45°','1±0,1×45°'))
 rough_lead(s,F((50,-22)),(137,175),w('body_ra','3,2','1,6'))
 for fn in (F,T,A):
  p0=fn((0,0));p1=fn((64,0));s.center((p0[0]-7,p0[1]),(p1[0]+5,p1[1]),anchors=[p0,p1])
 for x in (35,180):cut_mark(s,(x,110),'А',w('reverse_A',(0,1),(0,-1)))
 for y in (50,168):cut_mark(s,(75,y),'Б',(-1,0))
 s.line((204,240),(180,240),.22);s.arrow(180,240,-1,0);s.text(211,236,'В',7)
 # True bore axis and offset at entry, dimension perpendicular to bore.
 bore_center(s,mutation)
 if mutation=='wrong_bore_axis':s.center(A((0,-2)),A((64,cy(64)+4)))
 s.vd(318,105,120,335,335,w('entry','6±0,1','5±0,1'))
 diam(s,12,w('bore_d','⌀12±0,1','⌀13±0,1'))
 slope_angle(s,A((6/tan,0)),w('angle','12°±0,5°','13°±0,5°'),mutation)
 s.hd(422.5,435,36,57.5,57.5,w('groove_width','5±0,1','6±0,1'))
 s.hd(335,422.5,182,165,160,w('groove_x','35±0,1','36±0,1'))
 s.leader(A((37.5,19)),(448,43),(476,43),w('groove_d','⌀38±0,1','⌀39±0,1'))
 rough_lead(s,A((35,cy(35)+6/co)),(393,45),w('bore_ra','1,6','3,2'))
 # Removed section B and right view G: independently located ellipse centers.
 for fn,x,rx in [(B,15,49),(G,64,65)]:
  o=fn((0,0));q=fn((cy(x)+(1 if mutation=='wrong_ellipse_center' else 0),0));s.center((o[0]-rx,o[1]),(o[0]+rx,o[1]),anchors=[o,q])
  s.center((o[0],o[1]-rx),(o[0],o[1]+rx),anchors=[o])
  if abs(o[0]-q[0])>1:s.center((q[0],q[1]-20),(q[0],q[1]+20),anchors=[q])
  s.text(o[0]-7,o[1]-4,'О',3.5)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 for y,t in TT:s.text(405,y,w('wrong_TT',t,t.replace('к -Y','к +Y')) if y==337 else t,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0190.step',ROOT/'SPURV-0190.pdf')
