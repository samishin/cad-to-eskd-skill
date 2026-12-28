import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,radial
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,SymbolStyle
from reportlab.pdfbase import pdfmetrics
def F(p):return (218+2*p[0],110-2*p[1])
def L(p):return (107+2*p[0],110-2*p[1])
def Rv(p):return (472+2*p[0],110-2*p[1])
def A(p):return (107+2*p[0],234-2*p[1])
def B(p):return (218+2*p[0],234-2*p[1])
def V(p):return (45+2*p[0],343-2*p[1])
def G(p):return (230+2*p[0],343-2*p[1])
def D(p):return (447+p[0],203-p[1])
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
def cutmark(s,p,t,d=(0,1)):
 x,y=p;dx,dy=d
 # Short thick cutting-plane stroke collinear with the plane in view.
 s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy)
 s.text(x-12*dx,y-12*dy+2,t,7)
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
 _,so,(f,l,r,a,b,v,g,d)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0177 - Полувкладыш')
 w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6)
 for q,fn in ((f,F),(l,L),(r,Rv),(d,D)):outline(s,q,fn)
 for q,fn in ((a,A),(b,B),(v,V),(g,G)):outline(s,q['full'],fn);hatch(s,q,fn,mutation=='omit_hatch' and fn is A)
 for x,y,t in ((107,153,'А-А'),(280,153,'Б-Б'),(107,273,'В-В'),(292,267,'Г-Г')):
  s.text(x,y,w('wrong_B',t,'Д-Д') if t=='Б-Б' else t,w('small_A',7,5) if t=='А-А' else 7)
 heading(s,478,147,'Д','(1:1)')
 # True half-annulus radii, 180 degree angular coverage, axial length.
 s.hd(218,342,132,110,110,w('length','62±0,2','64±0,2'))
 s.leader(L(radial(32,138)),L(radial(41,138)),(26,L(radial(41,138))[1]),w('outer','R32±0,1','R33±0,1'))
 s.leader(L(radial(20,30)),(137,101),(114,101),w('inner','R20±0,1','R19±0,1'))
 s.center((33,110),(181,110),anchors=[(107,110)]);s.center((107,118),(107,39),anchors=[(107,110)])
 s.center((398,110),(546,110),anchors=[(472,110)]);s.center((472,118),(472,39),anchors=[(472,110)])
 s.center((207,110),(353,110),anchors=[(218,110),(342,110)])
 # Main view section A-A at true x28 from +X, and D auxiliary from below.
 for y in (41,115):cutmark(s,(274,y),'А',(-1,0))
 s.line((358,141),(358,115),.22);s.arrow(358,115,0,-1);s.text(367,143,'Д',7)
 # Groove longitudinal extent + local cross section angular addresses, no full-circumference claim.
 s.hd(218,262,244,234,190,w('gx','22±0,1','23±0,1'))
 s.hd(262,288,254,190,190,w('glen','13±0,1','14±0,1'))
 s.center((33,234),(181,234),anchors=[(107,234)]);s.center((107,242),(107,214),anchors=[(107,234)]);s.center((107,203),(107,159))
 s.leader(A(radial(22,65)),(162,159),(194,159),w('gr','R22±0,1','R23±0,1'))
 # Angles measured counterclockwise from the right split radius, two independent endpoints.
 angle(s,A((0,0)),23,0,40,w('ga','40°±0,5°','42°±0,5°'),(136,227),7)
 angle(s,A((0,0)),34,40,110,w('gb','70°±0,5°','68°±0,5°'),(114,210),7)
 # Auxiliary underside only is at 1:1 and shows where each actual longitudinal plane is cut.
 for yy,t in ((0,'Б'),(24,'В'),(-22,'Г')):
  for x in (439,517):cutmark(s,(x,203+yy),t,(0,1))
 # Each end hole true face, labeled from independent matching circular edges.
 for fn,y,z,r0,num in ((Rv,-24,10,2.5,'1'),(L,-22,13,3,'2')):
  p=fn((y,z));center(s,p,10,10)
  tip=fn((y,z+r0));bend=(p[0]+14,p[1]-21);s.leader(tip,bend,(bend[0]+20,bend[1]),w('swap_holes',num,'2' if num=='1' else '1'))
 # Actual axial hole floors: depth from entry to flat floor, on individual longitudinal sections.
 s.center((37,323),(69,323),anchors=[(45,323),(61,323)])
 s.hd(45,61,293,318,318,w('left_depth','8±0,1','9±0,1'))
 s.center((326,317),(363,317),anchors=[(334,317),(354,317)])
 s.hd(334,354,288,311,311,w('right_depth','10±0,1','11±0,1'))
 # General roughness, author-assigned all surfaces, no processing method or exceptions.
 style=SymbolStyle(h=3.5,H=7,short_x=3.5/math.sqrt(3),long_x=7/math.sqrt(3),shelf_end=28,width=.3,text_h=3.5)
 draw_symbol(s,(540,26),value=w('rough_value','Ra 3,2','Ra 6,3'),scale=w('rough_scale',1.5,1),style=style)
 # Signed Y and height Z for exact holes relative to original coordinates, not flipped view.
 xs=[29,64,114,165,216,278,379];ys=[355+10*i for i in range(4)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','Y±0,1','Z±0,1','Диаметр','Вход','Разрез'),('1',w('left_y','+24','+25'),w('left_z','10','9'),w('left_d','⌀5±0,1','⌀6±0,1'),'X=0','В-В'),('2',w('right_y','-22','-23'),w('right_z','13','14'),w('right_d','⌀6±0,1','⌀7±0,1'),'X=62','Г-Г')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(267,'1. Половина кольца: угол 180°±0,5°.'),(275,'2. X вправо на главном виде, начало на левом торце.'),(283,'3. +Y вправо на А-А; Z вверх от плоскости разъёма.'),(291,'4. Начало канавки от +Y; раскрытие к +Z.'),(299,'5. Отверстия 1, 2 глухие, с плоским дном.'),(307,'6. Материал, посадка, смазка и нагрузки не назначены.'),(315,'7. Учебная геометрия, не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material='',scale='2:1',page_format='А2',revision='01');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0177.step',ROOT/'SPURV-0177.pdf')
