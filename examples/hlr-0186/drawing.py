import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,polar
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,SymbolStyle
from reportlab.pdfbase import pdfmetrics
def F(p):return (150+2*p[0],110-2*p[1])
def T(p):return (150+2*p[0],245-2*p[1])
def A(p):return (455+2*p[0],110-2*p[1])
def B(p):return (430+2*p[0],226-2*p[1])
def D(p):return (487+p[0],282-p[1])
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
def shortdepth(s,x,a,b,xa,xb,end,y,t):
 for z,q in ((a,xa),(b,xb)):s.line((q,z),(x+(-2 if q>x else 2),z),.22)
 s.line((x,a-7),(x,b+7),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.line((x,y),(end,y),.22);s.text((x+end)/2,y-1.5,t,3.5)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,d)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0186 - Фланец со смещённым поясом')
 w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,d,D)
 s.text(455,35,'А-А',w('small_A',7,5));s.text(430,136,w('wrong_B','Б-Б','В-В'),7);heading(s,487,248,'В','(1:1)')
 # Outer stadium with two equal semicircles, one straight center distance.
 s.hd(102,198,161,181,181,w('length','48±0,2','50±0,2'))
 p=T(polar(-24,0,32,135));s.leader(p,(57,174),(29,174),w('radius','R32±0,2','R33±0,2'))
 # Distinct centres, not an assumed fit or coaxial outer outline.
 s.center((30,245),(270,245),anchors=[(102,245),(150,245),(198,245)])
 s.center((150,172),(150,318),anchors=[(150,245)])
 center(s,(178,251),18,17)
 s.text(145,239,'О1',3.5);s.text(190,259,'О2',3.5)
 for x in (29,271):cutmark(s,(x,251),'А',(0,-1))
 for y in (174,316):cutmark(s,(178,y),'Б',(-1,0))
 # Top hole/slot address labels.
 for i,(x,y,rr) in enumerate(((-30,15,3),(-30,-15,4),(43,8,2.5)),1):
  p=T((x,y));center(s,p,10,10)
  tip=T((x+rr,y));bend=(p[0]+13,p[1]-14 if i!=2 else p[1]+13);s.leader(tip,bend,(bend[0]+20,bend[1]),w('swap_holes',str(i),str(3-i) if i in (1,2) else str(i)))
 center(s,T((-35,2)),18,8);p=T((-27,2));s.leader(p,(112,256),(131,256),w('slot_tag','4','3'))
 # Two actual radial boundary tips, identified to the angular definition in TT.
 for ang,tag,bend,end in ((35,'К1',(228,208),(246,208)),(125,'К2',(153,203),(168,203))):
  tip=T(polar(14,-3,18,ang));s.leader(tip,bend,end,w('swap_groove',tag,'К2' if tag=='К1' else 'К1'))
 # Section A-A through the offset circular axis: diameters and independent heights.
 s.center((483,43),(483,57))
 # Preserve longitudinal stroke phase; trim only the final stroke near
 # bore size ⌀20±0,2 (ГОСТ 2.307-2011, п.5.31).
 from centerlines import center_segments
 end=120 if mutation=='bore_axis_restore' else 114 if mutation=='bore_axis_excess' else 117.8
 for p,q in center_segments((483,67),(483,120),anchors=[(483,69),(483,110)]):
  if p[1]<end:s.line(p,(483,min(q[1],end)),.2)
 s.hd(437,529,43,58,58,w('boss_d','⌀46±0,2','⌀48±0,2'))
 s.hd(463,503,123,110,110,w('bore','⌀20±0,2','⌀22±0,2'))
 s.vd(580,58,86,529,529,w('boss_height','14±0,1','15±0,1'));s.vd(580,86,110,567,567,w('base_t','12±0,2','13±0,2'))
 # B-B through sector annular groove; O2 remains at y=-3 in this projection.
 s.center((424,145),(424,246),anchors=[(424,226),(424,174)])
 for x,y,anchor,label in ((456,150,178,w('groove_inner','16±0,1','15,5±0,1')),(464,161,178,w('groove_outer','20±0,1','21±0,1'))):
  s.line((x,anchor),(x,y-2),.22);s.line((424,y),(x,y),.22);s.arrow(424,y,-1,0);s.arrow(x,y,1,0);s.dtext((424+x)/2,y-1.6,label)
 # Counterbore (axial step) and groove depth are measured from upper face.
 s.line((455,64),(511,64),.22);s.arrow(455,64,-1,0);s.arrow(511,64,1,0);s.dtext(483,62.4,w('cb','⌀28±0,2','⌀30±0,2'))
 shortdepth(s,360,174,184,378,396,385,167,w('cbdepth','5±0,1','6±0,1'))
 shortdepth(s,493,174,178,470,464,521,167,w('gdepth','2±0,1','3±0,1'))
 # Auxiliary bottom direction and actual opposite surface at separate scale.
 s.line((279,135),(279,113),.22);s.arrow(279,113,0,-1);s.text(288,137,'В',7)
 s.center((487,243),(487,321 if mutation in ('axis_old','old_both') else 317),anchors=[(487,282)]);s.center((425,282),(549,282),anchors=[(487,282)])
 # General roughness, all nominal surfaces; no assumed material-removal method.
 style=SymbolStyle(h=3.5,H=7,short_x=3.5/math.sqrt(3),long_x=7/math.sqrt(3),shelf_end=28,width=.3,text_h=3.5)
 draw_symbol(s,(540,26),value=w('rough_value','Ra 3,2','Ra 6,3'),scale=w('rough_scale',1.5,1),style=style)
 # Coordinates relative to O1. Slot true dimensions length x / width y.
 xs=[29,59,114,169,252,304];ys=[339+10*i for i in range(6)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Поз.','X±0,1','Y±0,1','Размер','Тип'),('1',w('h1x','-30','-29'),'15',w('h1d','⌀6±0,1','⌀7±0,1'),'Скв.'),('2','-30',w('h2y','-15','-14'),w('h2d','⌀8±0,1','⌀9±0,1'),'Скв.'),('3',w('h3x','43','44'),'8',w('h3d','⌀5±0,1','⌀6±0,1'),'Скв.'),('4',w('sx','-35','-36'),w('sy','2','3'),w('slot','16±0,1×6±0,1','17±0,1×6±0,1'),'Скв.')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(322,'1. О1: начало X,Y; X вправо, Y вверх. R32: обе крайние дуги.'),(329,w('boss_x','2. О2: X14±0,1 мм, Y-3±0,1 мм.','2. О2: X15±0,1 мм, Y-3±0,1 мм.')),(336,w('ga','3. К1 от +X 35°±0,5°, К2 от К1 90°±0,5°.','3. К1 от +X 37°±0,5°, К2 от К1 90°±0,5°.')),(343,'4. Углы от О2 против часовой стрелки. 16 и 20 от О2.'),(350,'5. Паз 4: длина по X, ширина по Y.'),(357,'6. Материал, посадки и нагрузки не назначены. Не для производства.')]:
  if mutation!='tt_missing':s.text(319 if mutation in ('tt_old','old_both') else 472,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material='',scale='2:1',page_format='А2',revision='01');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0186.step',ROOT/'SPURV-0186.pdf')
