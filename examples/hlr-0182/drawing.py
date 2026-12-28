import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,xy
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,SymbolStyle
from reportlab.pdfbase import pdfmetrics
def F(p):return (120+2*p[0],100-2*p[1])
def T(p):return (120+2*p[0],267-2*p[1])
def A(p):return (325+4*p[0],167-4*p[1])
def B(p):return (298+p[0],340-p[1])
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
def center(s,p,rx=12,ry=12):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
def cutmark(s,p,t,d=(-1,0)):
 x,y=p;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def angle(s,c,r,start,end,label,txt,r0):
 x,y=c;aa,bb=map(math.radians,(start,end))
 def point(rr,a):return (x+rr*math.cos(a),y-rr*math.sin(a))
 for a in (aa,bb):s.line(point(r0,a),point(r+3,a),.22)
 s.arc(x,y,r,start,end-start,.22);s.arrow(*point(r,aa),math.sin(aa),math.cos(aa));s.arrow(*point(r,bb),-math.sin(bb),-math.cos(bb));s.text(*txt,label,3.5)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0182 - Сектор с отбортовками')
 w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);hatch(s,a,A,mutation=='omit_hatch');outline(s,b,B)
 heading(s,458,61,w('wrong_A','А-А','В-В'),'(4:1)');heading(s,318,320,'Б','(1:1)')
 # Main front and top plan occupy the left area. Removed section A-A shows true meridian.
 s.center((120,58),(120,136),anchors=[(120,100)]);s.center((120,149),(120,280),anchors=[(120,267)])
 s.center((63,267),(236,267),anchors=[(120,267)])
 for yy in (150,277):cutmark(s,(120,yy),'А')
 angle(s,T((0,0)),124,0,115,w('sector','115°±0,5°','112°±0,5°'),(188,154),110)
 # Polar radius and angular addresses in the table; symbols refer to true circular openings on base.
 for num,r,theta,rr in (('1',32,30,2.5),('2',40,80,3)):
  x,y=xy(r,theta);p=T((x,y));center(s,p,11,11)
  tip=T((x-rr,y)) if num=='1' else T((x+rr,y));bend=(p[0]-17,p[1]-14) if num=='1' else (p[0]+20,p[1]+13)
  end=(bend[0]-22,bend[1]) if num=='1' else (bend[0]+22,bend[1])
  s.leader(tip,bend,end,w('swap_holes',num,'2' if num=='1' else '1'))
 # Auxiliary bottom view (from -Z) for opposite curved lip; direction marked from below front.
 s.line((244,135),(244,105),.22);s.arrow(244,105,0,-1);s.text(253,137,'Б',7)
 s.center((298,331),(298,402),anchors=[(298,340)]);s.center((263,340),(357,340),anchors=[(298,340)])
 # Meridional section radius dimensions from centre axis, tangent boundary visible in this section.
 s.center((325,76),(325,253),anchors=[(325,167),(325,82),(325,247)])
 for x,y,anchor,label in [(421,82,159,w('inner_tangent','24±0,1','25±0,1')),(517,247,167,w('outer_tangent','48±0,1','49±0,1'))]:
  s.line((x,anchor),(x,y+(-2 if y<anchor else 2)),.22);s.line((325,y),(x,y),.22);s.arrow(325,y,-1,0);s.arrow(x,y,1,0);s.dtext((325+x)/2,y-1.6,label)
 # Each bend radius points to the actual inner meridian arc, not apparent projection.
 q=math.sqrt(.5)
 s.leader(A((24-4*q,-4+4*q)),(432,194),(478,194),w('inner_bend','R4±0,1','R4,5±0,1'))
 s.leader(A((48+4*q,6-4*q)),(510,130),(468,130),w('outer_bend','R4±0,1','R4,5±0,1'))
 # Sheet thickness across the actual parallel faces, in material-free space outside the arrows.
 x=463;s.line((x,151),(x,176),.22);s.arrow(x,159,0,1);s.arrow(x,167,0,-1);s.line((x,151),(490,151),.22);s.text(476.5,149.5,w('gauge','2±0,1','2,2±0,1'),3.5)
 # Straight lips after tangent: upward outer and downward inner; no developed blank inference.
 s.vd(568,95,143,541,541,w('outer_lip','12±0,2','13±0,2'))
 s.vd(377,183,215,397,397,w('inner_lip','8±0,2','9±0,2'))
 # All surfaces author-assigned general Ra; method unspecified and no exceptions.
 style=SymbolStyle(h=3.5,H=7,short_x=3.5/math.sqrt(3),long_x=7/math.sqrt(3),shelf_end=28,width=.3,text_h=3.5)
 draw_symbol(s,(540,26),value=w('rough_value','Ra 3,2','Ra 6,3'),scale=w('rough_scale',1.5,1),style=style)
 # Coordinates refer to the central axis and start radius, not arc length or projected distance.
 xs=[29,59,114,172,251];ys=[321+10*i for i in range(4)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','R±0,1','Угол±0,5°','Диаметр'),('1',w('hole_r1','32','33'),w('hole_a1','30°','32°'),w('hole_d1','⌀5±0,1','⌀6±0,1')),('2',w('hole_r2','40','41'),w('hole_a2','80°','82°'),w('hole_d2','⌀6±0,1','⌀7±0,1'))]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(283,'1. Оба отгиба 90°±0,5°; один вверх, другой вниз.'),(291,'2. Размеры 24 и 48 от оси до линии касания.'),(299,'3. R и углы отверстий от оси и начального радиуса.'),(307,'4. Материал, развёртка, K-фактор и пружинение'),(315,'не назначены. Технология, нагрузка и контроль'),(323,'не подтверждены.'),(331,'5. Учебная геометрия, не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material='',scale='2:1',page_format='А2',revision='01');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0182.step',ROOT/'SPURV-0182.pdf')
