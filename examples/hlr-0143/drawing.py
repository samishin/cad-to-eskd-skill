from pathlib import Path
import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from roughness_symbol import general_finish,draw_symbol
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(95+2*p[0],95-2*p[1])
def G(p):return(242+2*p[0],95-2*p[1])
def A(p):return(95+2*p[0],252-2*p[1])
def B(p):return(395+2*p[0],95-2*p[1])
def C(p):return(245+2*p[0],252-2*p[1])
def D(p):return(395+2*p[0],252-2*p[1])
def E(p):
 a=math.radians(105);x=p[0]*math.cos(a)+p[1]*math.sin(a);y=-p[0]*math.sin(a)+p[1]*math.cos(a)
 return(535+5*(x-16),95-5*y)
def polar(r,a):a=math.radians(a);return(r*math.cos(a),r*math.sin(a))
def loc(x,y,a):
 a=math.radians(a);return(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a))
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
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0143','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,along,direction):
 x,y=p;u,v=along;dx,dy=direction
 s.line((x-3*u,y-3*v),(x+3*u,y+3*v),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def angle(s,c,r,ang,text,tx,ty):
 a=math.radians(ang);x,y=c;end=(x+r*math.cos(a),y-r*math.sin(a));s.arc(x,y,r,0,ang,.22)
 s.arrow(x+r,y,0,1);s.arrow(*end,-math.sin(a),-math.cos(a));s.text(tx,ty,text,3.5)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,g,a,b,c,d)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0143 - Втулка профильная')
 w=lambda key,v,m:m if mutation==key else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,g,G);outline(s,a['full'],A);hatch(s,a,A);hatch(s,b,B,mutation=='omit_hatch');outline(s,c['full'],C);hatch(s,c,C);outline(s,d['full'],D);hatch(s,d,D)
 # Outer diameters and independent axes on actual end view.
 for tip,bend,end,t in [(F(polar(28,135)),(35,52),(65,52),w('flange','⌀56±0,1','⌀57±0,1')),(F(polar(23,45)),(143,46),(176,46),w('body','⌀46±0,1','⌀47±0,1')),(G(polar(18.5,45)),(278,48),(310,48),w('counterbore','⌀37±0,1','⌀38±0,1')),(B(polar(12,40)),(432,76),(465,76),w('bore','⌀24±0,05','⌀25±0,05'))]:
  s.leader(tip,bend,end,t)
 for cx in (95,242,395):
  s.center((cx-62,95),(cx+62,95),anchors=[(cx,95)]);s.center((cx,33),(cx,157),anchors=[(cx,95)])
 # Real trace directions: line along radial plane, observer from rotated -Y.
 for ang,t in [(0,'А'),(105,'В'),(250,'Г')]:
  a0=math.radians(ang);u=(math.cos(a0),-math.sin(a0));dr=(-math.sin(a0),-math.cos(a0))
  for sg in (-1,1):
   pt=(95+sg*61*u[0],95+sg*61*u[1]);cut_mark(s,pt,t,u,dr)
 # Each numbered group points at its actual flat root.
 for ang,rr,be,en,t in [(0,16,(137,82),(149,82),'1'),(180,16,(51,108),(39,108),'1'),(250,17,(70,137),(53,137),'3')]:
  s.leader(F(polar(rr,ang)),be,en,t if mutation!='swap_labels' or t!='3' else '2')
 s.leader(B(polar(18,105)),(373,49),(358,49),'2')
 # Reference angular dimensions in the actual void; controlled angles in table.
 for fn,cx,ang,rad,tx,ty in [(F,95,105,14,108,80),(B,395,250,16,383,110)]:
  aa=math.radians(ang);o=(cx,95);p=(cx+21*math.cos(aa),95-21*math.sin(aa));s.center(o,p,anchors=[]);angle(s,o,rad,w('angle_arc_only',ang,ang+3) if ang==105 else w('angle2',ang,ang+5),w('angle' if ang==105 else 'angle2',f'{ang}°*',f'{ang+5}°*'),tx,ty)
 s.text(242,25,'Е',7);s.line((181,255),(181,245),.22);s.arrow(181,245,0,-1);s.text(183,239,'Е',7)
 s.line((113,95),(124,95),.22);s.arrow(124,95,1,0);s.text(118,87,'+X',3.5)
 s.text(395,25,'Б-Б',7)
 # True local enlargement, showing actual pair of rounded root corners.
 src=F(polar(16,105));s.circle(*src,12.8,.22);s.line((src[0]+9.05,src[1]+9.05),(104,66),.22);s.text(110,65,'Д',w('large_D',5.81,7))
 s.text(535,48,'Д (5:1)',w('large_D',5.81,7));s.c.saveState();p=s.c.beginPath();p.circle(*s.p(535,95),32*U);s.c.clipPath(p,stroke=0,fill=0);outline(s,f,E);s.c.restoreState();s.circle(535,95,32,.22)
 s.vd(572,77.5,112.5,535,535,w('slot2_width','7±0,1','8±0,1'))
 s.leader(E(loc(17+1/math.sqrt(2),2.5+1/math.sqrt(2),105)),(552,57),(585,57),w('slot2_R','2 скр. R1±0,1','2 скр. R2±0,1'))
 # axial section A-A, oblique sections В-В/Г-Г at real azimuths.
 s.text(95,164,'А-А',w('small_label',7,4));s.text(245,164,'В-В',7);s.text(395,164,'Г-Г',7)
 s.vd(29,172,252,51,39,w('height','40±0,1','41±0,1'))
 s.vd(164,236,252,151,151,w('flange_h','8±0,1','9±0,1'))
 s.leader(A((17.2,5)),(142,263),(177,263),w('cb_depth','Гл. 5±0,1','Гл. 6±0,1'))
 s.leader(A((22.5,39.5)),(153,177),(187,177),w('chamfer','1±0,1×45°','2±0,1×45°'))
 for x in (32,158):cut_mark(s,(x,212),'Б',(1,0),(0,1))
 for fn,cx in [(A,95),(C,245),(D,395)]:s.center((cx,166),(cx,259),anchors=[(cx,212)])
 # Explicit group floor surfaces on true axial sections, show radial distances in table.
 s.leader(A((16,23)),(137,196),(151,196),'1')
 s.leader(C((18,23)),(289,196),(306,196),'2')
 s.leader(D((17,23)),(437,196),(454,196),'3')
 s.line(C((18.5,2.5)),(295,267),.22);v=(C((18.5,2.5))[0]-295,C((18.5,2.5))[1]-267);m=math.hypot(*v);s.arrow(*C((18.5,2.5)),v[0]/m,v[1]/m);s.rough(295,267,w('cb_ra','3,2','6,3'))
 # table: radial L is flat-floor distance, not a circular radius.
 xs=[24,58,120,165,208,252,315];ys=[302,312,322,332,342]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Паз','Углы±1°','b±0,1','L±0,1','R±0,1','Кол.'),('1','0; 180°','4','16','0,6','2'),('2','105°','см. Д','18','см. Д','1'),('3','250°','5','17','0,8','1')]
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   if mutation=='table_address' and j==2 and i==3:t='17'
   if mutation=='table_phase' and j==3 and i==1:t='240°'
   s.text((xs[i]+xs[i+1])/2,ys[j+1]-2,t,3.3)
 s.text(25,350,'* Размеры для справок.',3.5,False)
 s.line((520.25,16),(524,22),.33);s.line((524,22),(530.75,10.3),.33);s.line((530.75,10.3),(560,10.3),.33);s.text(531.5,17.95,'Ra 6,3',3.5,False);s.text(565,17,'(',4);s.text(586,17,')',4);draw_symbol(s,(574,20))
 for y,t in [(314,'1. Пазы сквозные от верхнего торца до расточки.'),(320,'2. Углы от +X против часовой стрелки (верхний вид).'),(326,'3. L — расстояние от оси до плоского дна паза.'),(332,'4. R — два скругления корня каждого паза.'),(338,'5. Ra 1,6 — цилиндрические стенки отверстия.'),(344,'6. Ra 3,2 — поверхности пазов и расточки.'),(350,'7. Неуказанные ±0,2 мм, углы ±1°.'),(356,'8. Учебный нестандартный профиль. Не для производства.')]:s.text(405,y,t,3.1,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0143.step',ROOT/'SPURV-0143.pdf')
