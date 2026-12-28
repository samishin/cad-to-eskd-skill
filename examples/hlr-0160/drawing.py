import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,radial
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
def F(p):return (45+2*p[0],90-2*p[1])
def T(p):return (45+2*p[0],160-2*p[1])
def A(p):return (440+2*p[0],100-2*p[1])
def B(p):return (440+2*p[0],227-2*p[1])
def G(p):return (145+p[0],351-p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 for l in g['smooth']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.22)
def hatch(s,g,fn,skip=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]));path.lineTo(*s.p(*p[1]))
  for q in p[2:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if not skip:
  for k in range(0,1015,3):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0160','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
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
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0160 - Кожух с открытым подгибом');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,g,G)
 s.text(370,69,'А-А',w('small_A',7,5));s.text(370,197,w('wrong_B','Б-Б','В-В'),7)
 s.hd(45,245,65,86,86,w('length_dim','100±0,2','101±0,2'))
 p=F((32,-12));center(s,p,23,10);s.leader(F((32,-9)),(135,99),(154,99),w('swap_slot','1','2'))
 tip=F((32,-15));bend=(145,135);s.line(bend,tip,.22);u=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*u);s.arrow(*tip,u[0]/m,u[1]/m);s.rough(*bend,w('ra','3,2','1,6'))
 # Full projection from +Z below main view; section traces through true feature centres.
 for x,l in ((32,'А'),(72,'Б')):
  for yy in (153,320):cut_mark(s,(45+2*x,yy),l,w('reverse_cut',(-1,0),(1,0)) if l=='А' else (-1,0))
 # Reverse view from +Y to the true return lip.
 scaled_heading(s,95,338,'Г','(1:1)')
 s.line((252,145),(252,160),.22);s.arrow(252,160,0,1);s.text(258,141,'Г',7)
 p=G((-72,-17.5));center(s,p,7,6);s.leader(G((-69.5,-17.5)),(95,386),(114,386),w('swap_hole','2','1'))
 # Direct projected tangency-based dimensions of the formed geometry.
 s.hd(300,440,83,96,96,w('base_dim','70±0,2','71±0,2'))
 s.vd(265,108,148,288,288,w('web_dim','20±0,2','21±0,2'))
 s.vd(330,247,275,306,306,w('return_dim','14±0,2','15±0,2'))
 # Bend radii, actual inner curves. First leader runs exactly through circle center.
 c1=(-70,-4);c2=(-71.5,-24)
 a0=A(radial(c1,4,135));a1=A(radial(c1,-6,135));s.leader(a0,a1,(350,a1[1]),w('r1','R4±0,1','R5±0,1'))
 # Inner return radius at the uncut A portion, radial extension to a shelf.
 a0=A(radial(c2,2.5,315));a1=A(radial(c2,7.5,315));s.leader(a0,a1,(350,a1[1]),w('r2','R2,5±0,1','R3±0,1'))
 angle(s,A(c1),19,90,180,w('angle1','90°±1°','85°±1°'),(281,91),12)
 angle(s,B(c2),22,180,360,w('angle2','180°±1°','175°±1°'),(297,304),9)
 # Actual thickness between two planar faces (no presumed tooling), external arrows.
 a,b=B((-35,2)),B((-35,0));s.line((a[0],a[1]-8),(b[0],b[1]+8),.22);s.arrow(*a,0,1);s.arrow(*b,0,-1);s.line((a[0],a[1]-8),(426,a[1]-8),.22);s.text(399,a[1]-9.5,w('thickness','2±0,1','3±0,1'),3.5)
 # Open gap is derived by 180 degree return and R2.5, marked reference only.
 s.hd(292,302,241,247,247,'5*')
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 xs=[165,194,242,291,340,398];ys=[346,356,366,376]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','X±0,1','Z±0,1','Размер ±0,1','Плоскость'),('1','32','-12',w('slot_size','18×6','18×7'),'Стенка'),('2',w('hole_x','72','73'),'-17,5',w('hole_dia','⌀5','⌀6'),'Подгиб')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(321,'1. X от левого торца главного вида; Z вверх от низа основания.'),(329,'2. Основание и подгиб — от касания до торца; стенка — между касаниями.'),(337,'3. Ra 3,2 на кромках паза и отверстия. Заусенцы удалить.'),(345,'4. Неуказанные ±0,2 мм, углы ±1°. * Размер для справок.'),(353,'5. Развёртка не назначена. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0160.step',ROOT/'SPURV-0160.pdf')
