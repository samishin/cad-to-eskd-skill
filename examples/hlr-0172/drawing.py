import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,basis
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,SymbolStyle
from reportlab.pdfbase import pdfmetrics
C,P,V,N=basis(R['nominal']);Q=P[0]*V[0]+P[1]*V[1];K=2.5
def F(p):return (51+K*p[0],110-K*p[1])
def T(p):return (51+K*p[0],224-K*p[1])
def A(p):return (338+K*p[0],110-K*p[1])
def G(p):return (414+K*(p[0]-Q),224-K*p[1])
def arm(s,off=0):return (P[0]+s*V[0]+off*N[0],P[1]+s*V[1]+off*N[1])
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
def center(s,p,rx=12,ry=12):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
def cutmark(s,p,label):
 x,y=p;s.line((x,y),(x+6,y),.65);s.line((x,y+8),(x,y),.22);s.arrow(x,y,0,-1);s.text(x-2,y+16,label,7)
def angle(s,c,r,start,end,label,txt,r0):
 x,y=c;aa,bb=map(math.radians,(start,end))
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
 _,so,(t,f,a,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0172 - Пластина отогнутая')
 w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A,mutation=='omit_hatch');outline(s,g,G)
 s.text(430,30,'А-А',w('small_A',7,5));s.text(455,151,w('wrong_B','Б','В'),7)
 # Main front and axial section: inside bend radius and angular change.
 s.hd(51,131,128,110,110,w('base','32±0,2','31±0,2'))
 s.leader(F((C[0]+4*math.sin(math.radians(15)),C[1]-4*math.cos(math.radians(15)))),(121,87),(94,87),w('radius','R4±0,1','R4,5±0,1'))
 aligned(s,A(arm(0,1)),A(arm(48,1)),18,w('arm','48±0,2','50±0,2'))
 angle(s,F(C),40,-90,-60,w('angle','30°±0,5°','32°±0,5°'),(149,145),16)
 # Thickness between the actual two horizontal base faces; arrows external.
 x=356;yy=105;s.line((x,yy-9),(x,110+9),.22);s.arrow(x,yy,0,1);s.arrow(x,110,0,-1)
 s.line((x,yy-9),(393,yy-9),.22);s.text(375,yy-10.5,w('thickness','2±0,1','2,2±0,1'),3.5)
 # Section plane crosses the off-center arm hole y=-2: both ends marked.
 cutmark(s,(43,229),'А');cutmark(s,(250,229),'А')
 # Bottom plan: mounting base and both offset holes, measured in true orthogonal view.
 s.vd(33,194,254,51,51,w('width','24±0,2','25±0,2'))
 for xx,yy,r,num in ((10,-6,2.5,'1'),(22,5,3.5,'2')):
  p=T((xx,yy));center(s,p,11,11)
  tip=T((xx+r,yy));bend=(p[0]+15,p[1]+(7 if num=='1' else -24));end=(bend[0]+22,bend[1]);s.leader(tip,bend,end,w('swap_base',num,'2' if num=='1' else '1'))
 # Auxiliary view normal to the oblique arm. True taper starts and end points.
 tip=F(arm(24,1));u=(-N[0],N[1]);label_anchor=(tip[0]-18*u[0],tip[1]-18*u[1])
 if mutation=='wrong_aux_direction':u=(-u[0],-u[1])
 start=(tip[0]-18*u[0],tip[1]-18*u[1]);s.line(start,tip,.22)
 if mutation=='old_aux_arrow':s.arrow(*tip,*u)
 else:
  # View arrow, not a dimension arrow: ГОСТ 2.305-2008 §5.8, fig.14.
  head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*u[0],tip[1]-head*u[1]
  s.poly([tip,(bx-half*u[1],by+half*u[0]),(bx+half*u[1],by-half*u[0])],fill=1)
 s.text(label_anchor[0]-6,label_anchor[1]-2,'Б',7)
 left=G((Q,12));taper=G((Q+12,12));top=G((Q+48,4));bot=G((Q+48,-8))
 s.hd(left[0],taper[0],177,left[1],taper[1],w('taper','12±0,2','14±0,2'))
 # Width endpoint coordinates from the lower untapered edge, via extensions.
 s.vd(557,214,244,534,534,w('tip_width','12±0,2','13±0,2'))
 s.line((534,244),(549,244),.22);s.line((414,254),(549,254),.22)
 s.line((549,238),(549,260),.22);s.arrow(549,244,0,1);s.arrow(549,254,0,-1);s.text(570,263.5,w('tip_offset','4±0,2','3±0,2'),3.5)
 s.line((549,260),(559,265),.22);s.line((559,265),(583,265),.22)
 # Hole leader on true view (not elliptical plan).
 p=G((Q+33,-2));center(s,p,13,13);s.leader(G((Q+36,-2)),(p[0]+18,p[1]-18),(p[0]+40,p[1]-18),w('arm_tag','3','2'))
 # Authored general Ra with no exceptions; no method or phantom bracket.
 style=SymbolStyle(h=3.5,H=7,short_x=3.5/math.sqrt(3),long_x=7/math.sqrt(3),shelf_end=28,width=.3,text_h=3.5)
 draw_symbol(s,(540,26),value=w('rough_value','Ra 3,2','Ra 6,3'),scale=w('rough_scale',1.5,1),style=style)
 # Table coordinates measured across actual base and arm from defined edges.
 xs=[29,59,105,154,245];ys=[310+10*i for i in range(5)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','X / s ±0,1','Y ±0,1','Диаметр'),('1','10','6',w('hole1','⌀5±0,1','⌀6±0,1')),('2','22','17',w('hole2','⌀7±0,1','⌀8±0,1')),('3',w('hole_s','33','36'),w('hole_y','10','9'),w('hole3','⌀6±0,1','⌀7±0,1'))]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(304,'1. X от левого торца основания; s от касания гиба по плечу.'),(312,'2. Y от нижней прямой кромки, параллельно оси гиба.'),(320,'3. Координату s и диаметр отверстия 3 понимать по виду Б.'),(328,'4. Материал, термообработка, нагрузка и пружинение не назначены.'),(336,'5. Развёртка и технология не подтверждены. Учебный пример.'),(344,'6. Не для производства.')]:
  s.text(w('tt_old',410,271),y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material='',scale='2,5:1',page_format='А2',revision='01');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0172.step',ROOT/'SPURV-0172.pdf')
