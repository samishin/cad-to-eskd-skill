from geometry import ROOT,views,SCRIPTS,closed_loops
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
from centerlines import draw_center
def F(p):return (145+2*p[0],115-2*p[1])
def T(p):return (145+2*p[0],280-2*p[1])
def L(p):return (430+2*p[0],115-2*p[1]) # view from left, on right
def R(p):return (70+2*p[0],115-2*p[1]) # view from right, on left
def A(p):return (145+2*p[0],420-2*p[1])
def B(p):return (560+2*p[0],260-2*p[1])
def outline(s,g,fn,skip_radius=None):
 for l in g['sharp']+g['silhouette']:
  if skip_radius and all(abs(math.hypot(*p)-skip_radius)<.0001 for p in l):continue
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,hatch=True,removed=False):
 path=s.c.beginPath()
 for line in closed_loops(g['section']):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if hatch:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 if removed:
  for l in g['section']:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,tip,dx,dy,label):
 x,y=tip;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8);s.line((x-9*dx,y-9*dy),(x,y),s.thin);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+(1 if dx else 0),label,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def ext_thread(s,fn,mut=None):
 # Major envelope actual; minor line graphical only, 1.4 mm offset.
 x0=.3 if mut!='wrong_gap' else .7;r=11.3 if mut!='wrong_gap' else 11.7
 for z in (-r,r):s.line(fn((x0,z)),fn((20 if mut!='wrong_ext_bound' else 21,z)),s.thin)
 s.line(fn((20 if mut!='wrong_ext_bound' else 21,-12)),fn((20 if mut!='wrong_ext_bound' else 21,12)),.6)
def int_thread(s,fn,mut=None):
 # Major radius nominal 6, minor smooth 5.25. Full-profile boundary x78.
 x=78 if mut!='wrong_int_bound' else 79
 for z in (-6,6):s.line(fn((x,z)),fn((99.75,z)),s.thin)
 s.line(fn((x,-6)),fn((x,6)),.6)
def diameter_v(s,x,y1,y2,from_x,label,*,shelf=False):
 for y in (y1,y2):s.line((from_x,y),(x+(-2 if x<from_x else 2),y),s.thin)
 s.line((x,y1),(x,y2),s.thin);s.arrow(x,y1,0,-1);s.arrow(x,y2,0,1)
 if shelf:s.line((x,y1),(x,y1-14),s.thin);s.line((x,y1-14),(x+45,y1-14),s.thin);s.text(x+22.5,y1-15.5,label,3.5)
 else:s.dtext(x-1.8,(y1+y2)/2,label,True)
def short_chamfer(s,a,b,y,ya,yb,label,side):
 for x,q in ((a,ya),(b,yb)):s.line((x,q),(x,y+(-2 if y<q else 2)),s.thin)
 if side=='right':
  s.line((a-5,y),(b+32,y),s.thin);s.text(b+19,y-1.6,label,3.5)
 else:
  s.line((a-32,y),(b+5,y),s.thin);s.text(a-19,y-1.6,label,3.5)
 s.arrow(a,y,1,0);s.arrow(b,y,-1,0)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0260 — Палец регулировочный')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,l,r,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T);outline(s,l,L,11 if mut!='show_chamfer_ring' else None);outline(s,r,R,6.25 if mut!='show_chamfer_ring' else None)
 section(s,a,A,mut!='omit_hatch');section(s,b,B,True,removed=True)
 ext_thread(s,F,mut);ext_thread(s,T,mut);ext_thread(s,A,mut);int_thread(s,A,mut)
 if mut!='omit_arc':s.arc(430,115,22.6,45,270 if mut!='whole_arc' else 360,s.thin)
 s.arc(70,115,12,45,270,s.thin)
 # Actual axes; end views perpendicular axes, section lines independent.
 for x,y,rx,ry in ((430,115,34,26),(70,115,34,26),(560,260,34,26)):
  s.center((x-rx-4,y),(x+rx+4,y),anchors=[(x,y)]);s.center((x,y-ry-4),(x,y+ry+4),anchors=[(x,y)])
 for y in (115,280,420):draw_center(s,(137,y),(353,y),width=s.thin)
 # External major diameter thread designation on true nominal envelope, not root line.
 diameter_v(s,125,91,139,155,'M24×2–6g' if mut!='wrong_ext_note' else 'M24×3–6g')
 s.hd(145,345,45,93,89,'100±0,2' if mut!='wrong_length' else '101±0,2')
 s.hd(145,185,65,93,91,'20±0,1')
 s.hd(145,193,174,137,141,'24±0,1')
 s.hd(145,261,194,137,145,'58±0,1')
 # Ordinary chamfers shown, dimension lines with outward arrows, not false shelf.
 short_chamfer(s,145,147,157,137,139,'1±0,1×45°' if mut!='wrong_chamfer' else '2±0,1×45°','right')
 short_chamfer(s,341,345,157,145,141,'2±0,1×45°','left')
 diameter_v(s,365,85,145,335,'⌀30±0,1')
 # Section traces in actual face projection. 
 for q in ((134,280),(356,280)):mark(s,q,0,-1,'А')
 for q in ((225,235),(225,325)):mark(s,q,-1,0,'Б')
 s.text(245,365,'А–А' if mut!='wrong_A' else 'Б–Б',7);s.text(560,199,'Б–Б',7)
 # B-B transverse true section, across flats and major diameter.
 s.hd(526,594,217,260,260,'⌀34±0,1')
 edge=560+2*math.sqrt(17**2-13**2)
 s.vd(611,234,286,edge,edge,'26±0,1' if mut!='wrong_flat' else '27±0,1')
 # Inner designation attaches to thin nominal major line at mouth chamfer intersection.
 diameter_v(s,365,408,432,344.5,'M12×1,5–6H' if mut!='wrong_int_note' else 'M12×1,75–6H',shelf=True)
 s.hd(301,345,472,432,432.5,'22±0,1' if mut!='wrong_int_length' else '23±0,1')
 s.hd(289,345,490,430.5,432.5,'28±0,1' if mut!='wrong_depth' else '29±0,1')
 # Smooth cylindrical part of blind socket visible before symbolic thread.
 s.line((295,409.5),(295,430.5),s.thin);s.arrow(295,409.5,0,-1);s.arrow(295,430.5,0,1)
 s.line((295,409.5),(295,376),s.thin);s.line((250,376),(295,376),s.thin);s.text(272.5,374.4,'⌀10,5±0,1',3.5)
 # Inner ordinary chamfer, axial size on actual edge (two millimeters on paper).
 short_chamfer(s,343,345,377,409.5,407.5,'1±0,1×45°','left')
 # Confirmed local finishes. Mark a flat face edge and right cylindrical surface.
 rough(s,(560,286),(580,309),'3,2')
 rough(s,(310,250),(292,230),'1,6')
 notes=['1. Резьбы наружная и внутренняя — правые.',
 '    Условное изображение, не винтовая модель.',
 '2. Глубина глухого отверстия до плоского',
 '    дна, от правого торца.',
 '    ⌀10,5 — гладкий участок до резьбы.',
 '3. Ra 3,2 — обе лыски.',
 '    Ra 1,6 — правый гладкий цилиндр.',
 '4. Длины 20 и 22 — резьба полного',
 '    профиля, без сбега.',
 '5. Допуск угла фасок ±1°.',
 '6. Учебный лист. Не для производства.']
 if mut=='wrong_scope':notes[1]='    Винтовая геометрия подтверждена.'
 for i,q in enumerate(notes):s.text(652,432+9*i,q,3.5,False)
 if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0260',name='Палец регулировочный',material='',scale='2:1',page_format='А1',revision='02',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0260.step',ROOT/'SPURV-0260.pdf')
