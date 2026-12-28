from geometry import ROOT,views,SCRIPTS,closed_loops,R
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def F(p):return (85+2*p[0],100-2*p[1])
def T(p):return (85+2*p[0],272-2*p[1])
def E(p):return (535+2*p[0],100-2*p[1])
def A(p):return (360+2*p[0],220-2*p[1])
def B(p):return (360+2*p[0],303-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,lines,fn):
 p=s.c.beginPath()
 for line in closed_loops(lines):
  pts=[fn(q) for q in line];p.moveTo(*s.p(*pts[0]))
  for q in pts[1:]:p.lineTo(*s.p(*q))
  p.close()
 s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,4):s.line((k,0),(k-420,420),s.thin)
 s.c.restoreState()
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),tip,.3);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+1,t,7)
def table(s,cols,y,rows,title,sz=3.5,dy=9):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+dy*i),(cols[-1],y+dy*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+dy*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('СПУРВ.0314 — Блок с проёмом')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,e,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,589,415,.6)
 for g,fn in ((f,F),(t,T),(e,E)):outline(s,g,fn)
 for g,fn in ((a,A),(b,B)):
  if mut!='no_hatch':hatching(s,g['section'],fn)
  outline(s,g['full'],fn)
 s.text(426,157,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(426,240,'Б–Б',7)
 s.vd(58,52,100,85,85,'24');s.hd(85,285,119,100,100,'100')
 s.vd(48,140,272,85,85,'66')
 # Actual long-slot centers and shared longitudinal axis.
 s.center((117,206),(253,206),anchors=[(145,206),(225,206)])
 for x in (145,225):s.center((x,182),(x,230),anchors=[(x,206)])
 # Address centers by geometric origin labels, not arbitrary assumed datums.
 s.text(138,196,'Ц1',3.5);s.text(232,196,'Ц2',3.5)
 tip=T((30-10/math.sqrt(2),33+10/math.sqrt(2)));s.leader(tip,(120,181),(92,181),'2×R10')
 s.leader(T((40,49)),(166,154),(197,154),'1')
 s.leader(T((51,28)),(178,245),(205,245),'2')
 # Section traces through actual wedge X=51, and through step only X=65.
 for x,lab in ((187,'А'),(215,'Б')):
  for y in (130,283):mark(s,(x,y),(-1,0),lab)
 # Direct addresses of actual step plane and wedge tip in true A–A, above the cut.
 # Step depth measured from top to actual floor in B–B, external to section.
 s.vd(518,255,275,458,458,'10*' if mut!='wrong_depth' else '11*')
 # The wedge rise is defined by Y23 at Z0 and Y28 at Z24: coordinate table, not a second inconsistent slope dimension.
 rows=[('Элемент','X, мм','Y, мм','Z, мм'),('Ц1','30','33','0–24'),('Ц2','70','33','0–24'),
 ('1 Ступень','32–68','43–49','14–24'),('2 Клин','45–57','23–28','0–24')]
 if mut=='wrong_coordinate':rows[4]=('2 Клин','46–57','23–28','0–24')
 table(s,(32,105,174,246,320),321,rows,'Координатная схема проёма',3.5)
 s.text(32,375,'Клин: Y=23 при Z=0; Y=28 при Z=24.',3.5,False)
 s.text(32,384,'Между ними — одна плоскость. А-А: X=51; Б-Б: X=65.',3.5,False)
 notes=['1. X, Y от левого нижнего угла;', '    Z=0 — нижняя плоскость.', '2. * Размер для справок. Проём сквозной.', '    3. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(405,329+7*i,q,3.5,False)
 form1(s,designation='СПУРВ.0314',name='Блок с проёмом',material='',scale='2:1',page_format='А2',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0314.step',ROOT/'SPURV-0314.pdf')
