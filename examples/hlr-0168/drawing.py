import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,basis,radial
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
c1,c2,p1,p2,p3=basis(R['nominal']);q=math.sqrt(.5)
def F(p):return (45+2*p[0],105-2*p[1])
def T(p):return (45+2*p[0],315-2*p[1])
def A(p):return (355+2*p[0],145-2*p[1])
def B(p):return (355+2*p[0],250-2*p[1])
def G(p):return (270+p[0],389-p[1])
def web(s,off=0):return p1[0]+s*q-off*q,p1[1]+s*q+off*q
def uv(p):return (p[0]+p[1])*q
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
  for k in range(0,1015,3):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0168','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d=(-1,0)):
 x,y=p;dx,dy=d;s.line((x,y-3),(x,y+3),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y+2,t,7)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
def angle(s,center,r,start,end,label,txt,r0):
 x,y=center;aa,bb=map(math.radians,(start,end))
 def point(rr,a):return (x+rr*math.cos(a),y-rr*math.sin(a))
 for a in (aa,bb):s.line(point(r0,a),point(r+3,a),.22)
 s.arc(x,y,r,start,end-start,.22);s.arrow(*point(r,aa),math.sin(aa),math.cos(aa));s.arrow(*point(r,bb),-math.sin(bb),-math.cos(bb));s.text(*txt,label,3.5)
def aligned(s,a,b,offset,t):
 dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m;n=(dy,-dx);q=(a[0]+offset*n[0],a[1]+offset*n[1]);r=(b[0]+offset*n[0],b[1]+offset*n[1])
 for p,v in ((a,q),(b,r)):s.line(p,(v[0]+2*n[0],v[1]+2*n[1]),.22)
 s.line(q,r,.22);s.arrow(*q,-dx,-dy);s.arrow(*r,dx,dy)
 s.c.saveState();s.c.translate(*s.p((q[0]+r[0])/2+1.6*n[0],(q[1]+r[1])/2+1.6*n[1]));s.c.rotate(math.degrees(math.atan2(-dy,dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0168 - Переход ступенчатый листовой');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,g,G)
 s.text(435,58,'А-А',w('small_A',7,5));s.text(435,183,w('wrong_B','Б-Б','В-В'),7)
 s.hd(45,245,30,45.76,45.76,w('length_dim','100±0,2','101±0,2'))
 # Main plan: actual round holes on parallel pads, not projected oblique slot sizes.
 for x,y,r,l in ((18,13,3,'1'),(76,p3[0]+11,4,'2')):
  p=T((x,y));center(s,p,13,13)
  tip=T((x+r,y));bend=(p[0]+17,p[1]-16);s.leader(tip,bend,(bend[0]+16,bend[1]),w('swap_flat',l,'2' if l=='1' else '1'))
 tip=T((21,13));bend=(108,302);s.line(bend,tip,.22);u=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*u);s.arrow(*tip,u[0]/m,u[1]/m);s.rough(*bend,w('ra','3,2','1,6'))
 # Both actual cross cuts, one through closed slot, one through open end notch.
 for x,l in ((52,'А'),(8,'Б')):
  for yy in (144,323):cut_mark(s,(45+2*x,yy),l,w('reverse_cut',(-1,0),(1,0)) if l=='А' else (-1,0))
 # Auxiliary projection normal to straight web (physical oblique sizes).
 scaled_heading(s,320,301,'Г','(1:1)')
 tip=A(web(20,1.25));dx,dy=(q,q);s.line((tip[0]-14*dx,tip[1]-14*dy),tip,.22);s.arrow(*tip,dx,dy);s.text(tip[0]-16,tip[1]-16,'Г',7)
 p=G((52,uv(web(24))));center(s,p,13,7);s.leader(G((60,uv(web(24)))),(342,337),(360,337),w('swap_web','3','4'))
 s.leader(G((12,uv(web(14)))),(291,358),(307,358),w('swap_web','4','3'))
 # Two true bend radii and angles, tangency-defined straight pad lengths.
 y=A((0,2.5))[1];s.hd(355,411,159,y,y,w('low','28±0,2','29±0,2'))
 y=A((p3[0],p3[1]+1.25))[1];x0=A((p3[0],0))[0];x1=A((p3[0]+22,0))[0];s.hd(x0,x1,69,y,y,w('high','22±0,2','23±0,2'))
 t0=A(radial(c1,3,-65));t1=A(radial(c1,-8,-65));s.leader(t0,t1,(375,t1[1]),w('r1','R3±0,1','R4±0,1'))
 t0=A(radial(c2,5,110));t1=A(radial(c2,-9,110));s.leader(t0,t1,(522,t1[1]),w('r2','R5±0,1','R6±0,1'))
 angle(s,A(c1),20,-90,-45,w('a1','45°±0,5°','50°±0,5°'),(436,157),11)
 angle(s,A(c2),20,90,135,w('a2','45°±0,5°','40°±0,5°'),(451,77),15)
 # Actual straight web tangency-to-tangency length measured on its face.
 aligned(s,B(web(0,1.25)),B(web(34,1.25)),19,w('web','34±0,2','35±0,2'))
 # Thickness between real upper and lower planar surfaces of the raised pad.
 a,b=B((p3[0]+13,p3[1]+1.25)),B((p3[0]+13,p3[1]-1.25));s.line((a[0],a[1]-8),(b[0],b[1]+8),.22);s.arrow(*a,0,1);s.arrow(*b,0,-1);s.line((a[0],a[1]-8),(545,a[1]-8),.22);s.text((a[0]+545)/2,a[1]-9.5,w('thickness','2,5±0,1','3±0,1'),3.5)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 xs=[26,58,108,151,202,256];ys=[347+10*i for i in range(6)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','X±0,1','u±0,1','Размер','Поверхность'),('1','18','13','⌀6±0,1','Низкая'),('2','76','11','⌀8±0,1','Высокая'),('3','52','24',w('slot_size','16×5±0,1','16×6±0,1'),'Стенка'),('4','0*',w('notch_s','14','15'),'12×8±0,2','Вырез с торца')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(313,'1. X от левого торца; u низкой полки от свободного края.'),(321,'2. u высокой полки от гиба; u стенки от нижнего касания.'),(329,'3. Вырез 4 открыт с торца X=0; u его середины по стенке.'),(337,'4. Ra 3,2 на кромках отверстий и вырезов. Заусенцы удалить.'),(345,'5. Перепад верхних полок 27,12* мм. * Размер для справок.'),(353,'6. Развёртка не назначена. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0168.step',ROOT/'SPURV-0168.pdf')
