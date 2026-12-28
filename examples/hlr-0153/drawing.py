import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,radial
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
def F(p):return (45+2*p[0],106-2*p[1])
def T(p):return (45+2*p[0],240-2*p[1])
def A(p):return (435+2*p[0],100-2*p[1])
def B(p):return (435+2*p[0],245-2*p[1])
def G(p):return (137+p[0],370-p[1])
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
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0153','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d=(-1,0)):
 x,y=p;dx,dy=d;s.line((x,y-3),(x,y+3),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y+2,t,7)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def angle(s,fn,a,t,rr=38,label=None):
 x,y=fn((0,0));theta=math.radians(a)
 s.arc(x,y,rr,0,a,.22);s.arrow(x+rr,y,0,1);s.arrow(x+rr*math.cos(theta),y-rr*math.sin(theta),-math.sin(theta),-math.cos(theta))
 aa=theta/2;pos=label or (x+(rr-12)*math.cos(aa),y-(rr-12)*math.sin(aa)-1);s.text(*pos,t,3.5)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0153 - Обечайка защитная');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,g,G)
 s.text(435,24,'А-А',w('small_A',7,5));s.text(435,167,w('wrong_B','Б-Б','В-В'),7)
 s.hd(45,245,21,42,42,w('length_dim','100±0,2','101±0,2'))
 s.vd(30,42,154,45,245,'56*')
 # Main front and true top: cut trace transversely through radial holes.
 for x,l in ((32,'А'),(72,'Б')):
  for yy in (170,310):cut_mark(s,(45+2*x,yy),l,w('reverse_cut',(-1,0),(1,0)) if l=='А' else (-1,0))
 # True left flange slot is visible from -Y.
 center(s,F((63,-9)),21,10);s.leader(F((63,-6.5)),(200,114),(216,114),'3' if mutation!='swap_slot' else '4')
 # Top projection through radial openings. IDs point to the physical contour at axial extrema.
 for x,phi,d,l in [(32,35,7,'1'),(72,125,5,'2')]:
  yy,_=radial(32,phi);p=T((x,yy));center(s,p,12,10)
  tip=T((x+d/2,yy));bend=(p[0]+22,p[1]-18 if l=='1' else p[1]+18);s.leader(tip,bend,(bend[0]+18,bend[1]),w('swap_radial',l,'2' if l=='1' else '1'))
 # Looking from +Y, opposite main view: true right flange, reverse X reading.
 scaled_heading(s,87,325,'Г','(1:1)')
 s.line((260,165),(260,176),.22);s.arrow(260,176,0,1);s.text(269,168,'Г',7)
 center(s,G((-20,-13)),6,6);s.leader(G((-22.5,-13)),(96,377),(85,377),'4')
 s.leader(G((-96,-17)),(55,359),(70,359),'5')
 # Radial profile with actual half-annular cross-section, straight flanges and holes.
 for fn,phi,l in ((A,35,'1'),(B,125,'2')):
  x,y=fn((0,0));s.center((x-71,y),(x+71,y),anchors=[(x,y)]);s.center((x,y-70),(x,y+12),anchors=[(x,y)])
  s.center(fn(radial(10,phi)),fn(radial(36,phi)),anchors=[fn(radial(31,phi))])
  angle(s,fn,phi,w('angle'+l,f'{phi}°±0,5°',f'{phi+5}°±0,5°'),38,label=(457,96) if l=='1' else (450,225))
  tip=fn(radial(32,phi));bend=(tip[0]+(12 if l=='1' else -14),tip[1]-11);s.leader(fn(radial(30,phi+math.degrees(math.asin((3.5 if l=='1' else 2.5)/30)))),bend,(bend[0]+(14 if l=='1' else -14),bend[1]),l)
 # Inner radius from real arc, thickness radial at crown (local straight dimension).
 s.leader(A(radial(30,105)),(391,29),(350,29),w('radius','R30±0,2','R31±0,2'))
 p0=A(radial(26,75));p1=A(radial(37,75));u,v=radial(1,75);s.line(p0,p1,.22);s.arrow(*A(radial(30,75)),u,-v);s.arrow(*A(radial(32,75)),-u,v);s.line(p1,(507,p1[1]),.22);s.text((p1[0]+507)/2,p1[1]-1.5,w('thickness','2±0,1','3±0,1'),3.5)
 s.vd(350,100,136,371,371,w('left_len','18±0,2','19±0,2'))
 s.vd(520,100,148,499,499,w('right_len','24±0,2','25±0,2'))
 # Angle 180° established by opposite radial tangencies and exact half-circle.
 angle(s,A,180,w('sweep','180°±1°','175°±1°'),51,label=(409,70))
 # Local roughness on actual slot edge and all hole/notch edges by TT.
 tip=F((63,-11.5));bend=(204,139);s.line(bend,tip,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,w('wrong_ra','3,2','1,6'))
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 # Table: X measured from same left end, Z from axis level; no duplicate phi dimensions.
 xs=[153,180,223,272,327,398];ys=[331+10*i for i in range(7)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','X±0,1','Размер','Z±0,1','Примечание'),
       ('1','32',w('d1','⌀7±0,1','⌀8±0,1'),'-','Радиальное'),
       ('2','72',w('d2','⌀5±0,1','⌀6±0,1'),'-','Радиальное'),
       ('3','63','16×5±0,1','-9','Левая полка'),
       ('4',w('x4','20','21'),'⌀5±0,1','-13','Правая полка'),
       ('5','92*','8×7±0,2','-17*','Открытый вырез')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(321,'1. X от левого торца главного вида; Z от оси обечайки.'),(329,'2. Углы от правой горизонтальной полуоси на А-А и Б-Б.'),(337,'3. Ra 3,2 на кромках отверстий и вырезов. Заусенцы удалить.'),(345,'4. Неуказанные ±0,2 мм, углы ±1°. * Размер для справок.'),(353,'5. Развёртка не назначена. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0153.step',ROOT/'SPURV-0153.pdf')
