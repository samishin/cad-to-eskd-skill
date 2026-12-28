import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,SymbolStyle
from reportlab.pdfbase import pdfmetrics
def F(p):return (150+2*p[0],110-2*p[1])
def T(p):return (150+2*p[0],236-2*p[1])
def A(p):return (440+2*p[0],110-2*p[1])
def B(p):return (440+2*p[0],228-2*p[1])
def V(p):return (487+p[0],302-p[1])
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
def cutmark(s,p,t,d=(0,-1)):
 x,y=p;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,v,_)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0191 - Чашка прямоугольная')
 w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,v,V)
 s.text(440,36,'А-А',w('small_A',7,5));s.text(440,153,w('wrong_B','Б-Б','Г-Г'),7);heading(s,487,264,'В','(1:1)')
 # Main front and top plan have standard first-angle relation. Outer rim dimensions.
 s.vd(33,54,110,50,62,w('height','28±0,2','29±0,2'))
 s.hd(50,250,321,282,282,w('length','100±0,2','102±0,2'))
 s.vd(33,166,306,74,74,w('width','70±0,2','72±0,2'))
 q=math.sqrt(.5);s.leader(T((38+12*q,23+12*q)),(263,149),(292,149),w('corner','R12±0,1','R13±0,1'))
 # O is geometric centre of outer rounded rectangle; hole addresses use this origin.
 s.center((42,236),(258,236),anchors=[(150,236)]);s.center((150,159),(150,313),anchors=[(150,236)])
 s.text(145,232,'О',3.5)
 # Actual section planes, not tangent cuts.
 for yy,tx,ty in ((157,156,159),(312,116,314)):
  s.line((132,yy-3),(132,yy+3),.65);s.line((140,yy),(132,yy),.22);s.arrow(132,yy,-1,0);s.text(tx,ty,'А',7)
 for x in (43,257):cutmark(s,(x,256),'Б',(0,-1))
 # Local through-wall notch, true width at open top.
 s.hd(120,144,148,166,166,w('notch_width','12±0,1','13±0,1'))
 s.vd(529,54,70,510,510,w('notch_depth','8±0,1','9±0,1'))
 # One bottom bend merit dimension, applicable to all four inner transitions per TT.
 s.leader(A((-29-4*q,6-4*q)),(391,91),(421,91),w('bottom_r','R4±0,1','R4,5±0,1'))
 # Constant wall thickness between actual opposing vertical surfaces.
 s.line((363,76),(381,76),.22);s.arrow(370,76,1,0);s.arrow(374,76,-1,0)
 s.line((363,76),(337,76),.22);s.text(350,74.5,w('gauge','2±0,1','2,2±0,1'),3.5)
 # Hole locations on actual circles only, tied to separate table rows.
 for i,(x,y,rr) in enumerate(((-22,-10,3),(18,9,4)),1):
  p=T((x,y));center(s,p,11,11)
  tip=T((x+rr,y));bend=(p[0]+14,p[1]-14 if i==1 else p[1]+13);s.leader(tip,bend,(bend[0]+20,bend[1]),w('swap_holes',str(i),str(3-i)))
 p=F((22,17));center(s,p,10,10);s.leader(F((25,17)),(207,64),(226,64),w('side_tag','3','2'))
 # Rear additional projection: only the notch on opposite wall is shown at actual 1:1.
 s.line((265,177),(265,193),.22);s.arrow(265,193,0,1);s.text(276,175,'В',7)
 # General author-assigned roughness, method not specified.
 style=SymbolStyle(h=3.5,H=7,short_x=3.5/math.sqrt(3),long_x=7/math.sqrt(3),shelf_end=28,width=.3,text_h=3.5)
 draw_symbol(s,(540,26),value=w('rough_value','Ra 3,2','Ra 6,3'),scale=w('rough_scale',1.5,1),style=style)
 xs=[29,59,114,169,252,304];ys=[339+10*i for i in range(5)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','X±0,1','Y/Z±0,1','Диаметр','Поверхн.'),('1',w('h1x','-22','-21'),w('h1y','-10','-9'),w('h1d','⌀6±0,1','⌀7±0,1'),'Дно'),('2',w('h2x','18','19'),w('h2y','9','10'),w('h2d','⌀8±0,1','⌀9±0,1'),'Дно'),('3',w('h3x','22','23'),w('h3z','17','18'),w('h3d','⌀6±0,1','⌀7±0,1'),'Стенка')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(310,'1. О на виде сверху: начало X,Y; X вправо, Y вверх.'),(318,'2. Для 3: Z от наружной плоскости дна. Все отверстия сквозные.'),(326,w('notch_x','3. Вырез в стенке +Y: середина X-9±0,1 мм.','3. Вырез в стенке +Y: середина X-8±0,1 мм.')),(334,'4. R12: все наружные углы. R4: все внутренние гибы дна.'),(342,'5. Материал, вытяжка, развёртка и пружинение не назначены.'),(350,'6. Учебная геометрия, не для производства.')]:
  s.text(410,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material='',scale='2:1',page_format='А2',revision='01');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0191.step',ROOT/'SPURV-0191.pdf')
