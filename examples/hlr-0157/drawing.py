import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,radial,height
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
th=math.radians(20);si,co=math.sin(th),math.cos(th)
def F(p):return (45+2*p[0],100-2*p[1])
def T(p):return (45+2*p[0],260-2*p[1])
def A(p):return (310+2*p[0],100-2*p[1])
def B(p):return (310+2*p[0],235-2*p[1])
def G(p):return (230+p[0],260-p[1])
def proj(x):return co*x+si*height(x)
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
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0157','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d=(0,-1)):
 x,y=p;dx,dy=d;s.line((x-3,y),(x+3,y),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x,y-12*dy+2,t,7)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
def aligned(s,a,b,offset,t):
 dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m;n=(dy,-dx);q=(a[0]+offset*n[0],a[1]+offset*n[1]);r=(b[0]+offset*n[0],b[1]+offset*n[1])
 for p,v in ((a,q),(b,r)):s.line(p,(v[0]+2*n[0],v[1]+2*n[1]),.22)
 s.line(q,r,.22);s.arrow(*q,-dx,-dy);s.arrow(*r,dx,dy)
 s.c.saveState();s.c.translate(*s.p((q[0]+r[0])/2+1.6*n[0],(q[1]+r[1])/2+1.6*n[1]));s.c.rotate(math.degrees(math.atan2(-dy,dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def slope_angle(s,o,t,reverse=False):
 x,y=o;r=36;u=math.radians(20);s.line(o,(x+r+6,y),.22);s.line(o,(x+(r+6)*math.cos(u),y-(r+6)*math.sin(u)),.22);s.arc(x,y,r,0,20,.22);s.arrow(x+r,y,0,1);s.arrow(x+r*math.cos(u),y-r*math.sin(u),-math.sin(u),-math.cos(u));s.text(x+24,y-1.6,t,3.5)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0157 - Сектор монтажный наклонный');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,g,G)
 s.text(382,20,'А-А',w('small_A',7,5));s.text(382,148,w('wrong_B','Б-Б','В-В'),7)
 # Slope angle between actual top and horizontal reference, located in main view.
 x0=65*math.cos(math.radians(15));slope_angle(s,F((x0,height(x0))),w('slope','20°±0,5°','22°±0,5°'))
 # Auxiliary sight-line normal to incline, true circular holes.
 tip=F((54,height(54)));u=(si,co);s.line((tip[0]-14*u[0],tip[1]-14*u[1]),tip,.22);s.arrow(*tip,*u);s.text(tip[0]+8,tip[1]-10,'Г',7)
 scaled_heading(s,265,190,'Г','(1:1)')
 # Main plan: actual radial boundaries and common center O.
 o=T((0,0));s.center((o[0]-12,o[1]),(o[0]+125,o[1]),anchors=[o]);s.center((o[0],o[1]-20),(o[0],o[1]+20),anchors=[o]);s.text(o[0]-7,o[1]-3,'О',3.5);s.line(o,(o[0]+18,o[1]),.22);s.arrow(o[0]+18,o[1],1,0);s.text(o[0]+14,o[1]-4,'X',3.5)
 for phi,r,l in [(-45,55,'П1'),(15,65,'П2'),(70,65,'П3')]:
  s.center(o,T(radial(r+4,phi)),anchors=[o])
  if l=='П1':tip=T(radial(37,phi));bend=(82,329);end=(59,329)
  elif l=='П2':tip=T(radial(60,phi));bend=(187,198);end=(209,198)
  else:tip=T(radial(36,phi));bend=(50,162);end=(29,162)
  s.leader(tip,bend,end,w('swap_rays',l,'П3' if l=='П2' else 'П2' if l=='П3' else l))
 # Arc radii on actual curved surfaces.
 for p,bend,end,label in [(T(radial(20,-25)),T(radial(35,-25)),(137,T(radial(35,-25))[1]),w('ri','R20±0,2','R21±0,2')),(T(radial(55,-25)),T(radial(72,-25)),(211,T(radial(72,-25))[1]),w('r1','R55±0,2','R56±0,2')),(T(radial(65,45)),T(radial(82,45)),(209,T(radial(82,45))[1]),w('r2','R65±0,2','R66±0,2'))]:
  s.leader(p,bend,end,label)
 # X,Y entry addresses and actual section marks: observer -Y looks toward +Y.
 for y,l,xs in [(0,'А',(74,185)),(20,'Б',(50,185))]:
  for x in xs:cut_mark(s,(x,T((0,y))[1]),l,w('reverse_cut',(0,-1),(0,1)) if l=='А' else (0,-1))
 # True radial projection circles (not ellipses fabricated from top outline).
 for x,y,d,l in [(36,0,8,'1'),(45,20,10,'2')]:
  p=G((proj(x),y));center(s,p,8,7);center(s,T((x,y)),10,10)
  tip=(p[0]+d/2,p[1]);bend=(p[0]+28,p[1]+13) if l=='1' else (p[0]+13,p[1]-8);s.leader(tip,bend,(bend[0]+10,bend[1]),w('swap_holes',l,'2' if l=='1' else '1'))
 # Height at X20 on actual A-A inner radius, normal axes on both true sections.
 s.vd(295,A((20,22))[1],A((20,0))[1],A((20,22))[0],A((20,0))[0],w('height','22±0,1','23±0,1'))
 for fn,x,depth in [(A,36,height(36)/co),(B,45,12+5/math.tan(math.pi/3))]:
  p=(x,height(x));q=(x+si*depth,p[1]-co*depth);s.center(fn((p[0]-si*4,p[1]+co*4)),fn((q[0]+si*4,q[1]-co*4)),anchors=[fn(p),fn(q)])
 # Ra on actual top plane, near opposite bottom-free area; general/bracket physical scales.
 tip=A((49,height(49)));bend=(452,47);s.line(bend,tip,.22);u=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*u);s.arrow(*tip,u[0]/m,u[1]/m);s.rough(*bend,w('ra','1,6','3,2'))
 p=(45,height(45));q=(p[0]+12*si,p[1]-12*co);aligned(s,B(p),B(q),47,w('depth','12±0,1','13±0,1'))
 # True cone side, angle specified via leader; apex position verified independently.
 tip=5/math.tan(math.pi/3);pp=(q[0]+.5*tip*si+2.5*co,q[1]-.5*tip*co+2.5*si)
 s.leader(B(pp),(455,226),(495,226),w('cone','Конус 120°±1°','Конус 118°±1°'))
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 # Control the independent plan angles by table, no redundant accumulated dimensions.
 xs=[26,65,123,180,236,300,390];ys=[346+9*i for i in range(4)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Отв.','X±0,1','Y±0,1','Диаметр','Глубина','Окончание'),('1','36','0',w('d1','⌀8±0,1','⌀9±0,1'),'-','Сквозное'),('2',w('x2','45','46'),'20',w('d2','⌀10±0,1','⌀11±0,1'),'По Б-Б','Коническое дно')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.1,val,3.3)
 xs2=[26,65,123,180,236];ys2=[379,388,397,406]
 for x in xs2:s.line((x,ys2[0]),(x,ys2[-1]),.22)
 for y in ys2:s.line((xs2[0],y),(xs2[-1],y),.22)
 rows=[('Луч','П1','П2','П3'),('Угол',w('angle1','-45°','-44°'),w('angle2','15°','18°'),w('angle3','70°','71°')),('Допуск','±0,5°','±0,5°','±0,5°')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs2[i]+xs2[i+1])/2,ys2[j+1]-2.1,val,3.3)
 for y,txt in [(313,'1. X, Y от О в проекции сверху; Y вверх, X вправо.'),(321,'2. Углы лучей от +X, против часовой стрелки.'),(329,'3. X, Y отверстий — центры входа; оси нормальны к наклону.'),(337,'4. Ra 3,2 — стенки отверстий. Заусенцы удалить.'),(345,'5. Неуказанные ±0,2 мм, углы ±1°.'),(353,'6. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0157.step',ROOT/'SPURV-0157.pdf')
