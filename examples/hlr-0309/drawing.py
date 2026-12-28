from geometry import ROOT,views,SCRIPTS,closed_loops,R
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def F(p):return (175+2*p[0],145-2*p[1])
def T(p):return (175+2*p[0],305-2*p[1])
def A(p):return (650+2*p[0],145-2*p[1])
def B(p):return (510+2*p[0],395-2*p[1])
def E(p):return (415+2*p[0],145-2*p[1])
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
 for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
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
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0309 — Кольцо с карманами')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,e,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6)
 for g,fn in ((f,F),(t,T),(e,E)):outline(s,g,fn)
 for g,fn in ((a,A),(b,B)):
  if mut!='no_hatch':hatching(s,g['section'],fn)
  outline(s,g['full'],fn)
 s.text(650,45,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(510,273,'Б–Б',7);s.text(415,28,'В',7)
 # Front reference diameter/height, central axes.
 s.hd(75,275,166,145,145,'⌀100');s.vd(55,73,145,75,75,'36')
 s.center((175,66),(175,151),anchors=[(175,73),(175,145)])
 # Direct true groove depths in longitudinal cut, outside the body.
 s.vd(778,73,97,720,720,'12' if mut!='wrong_depth' else '13');s.vd(778,129,145,700,700,'8')
 # Actual cut planes and side-view arrow. Top view from +Z; arrow V looking from bottom.
 for x in (61,289):mark(s,(x,305),(0,-1),'А')
 for x in (64,286):mark(s,(x,85),(0,1),'Б')
 s.line((294,139),(294,118),.3);s.arrow(294,118,0,-1);s.text(294,151,'В',7)
 # Actual nominal concentric base axes plus separate pocket centers.
 for fn,off in ((T,9),(E,-7),(B,9)):
  cx,cy=fn((0,0));px,py=fn((off,0))
  s.center((cx-106,cy),(cx+106,cy),anchors=[(cx,cy),(px,py)])
  s.center((cx,cy-106),(cx,cy+106),anchors=[(cx,cy)])
  s.center((px,cy-2*26-5),(px,cy+2*26+5),anchors=[(px,py)])
 # Diameter leaders tied to physical actual circles. General bore diameter on top view.
 s.leader(T((0,-15)),(135,365),(96,365),'⌀30')
 s.leader(T((27,0)),(288,272),(325,272),'⌀36')
 s.leader(T((9,26)),(226,227),(264,227),'⌀52')
 s.leader(E((17,0)),(505,171),(540,171),'⌀48')
 s.leader(E((-7,32)),(340,55),(305,55),'⌀64')
 # Center coordinates independently attached to the vertical centerlines with a direct offset size.
 s.hd(175,193,188,199,248,'9',short=True)
 s.hd(401,415,261,209,251,'7',short=True)
 notes=['1. X — вправо на торцевых видах.', '2. Осевой проход — центр X=0.', '3. Верхний карман смещён вправо;', '    сообщается с осевым проходом.', '4. Нижний карман смещён влево;', '    с осевым проходом не сообщается.', '5. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(652,455+9*i,q,3.5,False)
 form1(s,designation='СПУРВ.0309',name='Кольцо с карманами',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0309.step',ROOT/'SPURV-0309.pdf')
