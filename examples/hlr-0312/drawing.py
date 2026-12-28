from geometry import ROOT,views,SCRIPTS,closed_loops,R
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def F(p):return (100+2*p[0],195-2*p[1])
def T(p):return (100+2*p[0],315-2*p[1])
def A(p):return (300+2*p[0],195-2*p[1])
def B(p):return (480+2*p[0],195-2*p[1])
def E(p):return (300+2*p[0],315-2*p[1])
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
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('СПУРВ.0312 — Ролик с лысками')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,e,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,589,415,.6)
 for g,fn in ((f,F),(t,T),(e,E)):outline(s,g,fn)
 for g,fn in ((a,A),(b,B)):
  if mut!='no_hatch':hatching(s,g['section'],fn)
  outline(s,g['full'],fn)
 s.text(300,24,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(480,24,'Б–Б',7);s.text(300,242,'В',7)
 # Main dimensions located outside CAD projection.
 s.vd(26,67,195,50,56,'64');s.hd(40,160,43,77,77,'⌀60')
 s.leader(T((0,10)),(153,265),(190,265),'⌀20')
 # Actual end plane to truncation shoulder dimensions, not apparent flat lengths.
 s.vd(384,182,195,352,344,'6,5' if mut!='wrong_flat_depth' else '7')
 s.vd(398,67,74,430,426,'3,5')
 # Radius leaders to actual untouched toroidal meridional arcs.
 p=A((-22-8/math.sqrt(2),8-8/math.sqrt(2)));s.leader(p,(215,220),(182,220),'R8' if mut!='wrong_radius' else 'R7')
 p=B((25+5/math.sqrt(2),59+5/math.sqrt(2)));s.leader(p,(563,44),(586,44),'R5')
 # Actual offsets from axis to flat plane, shown on true axial sections.
 s.hd(300,352,228,202,182,'26')
 s.hd(426,480,38,74,60,'27')
 for fn in (F,A,B):
  cx,cy=fn((0,0));s.center((cx,cy-135),(cx,cy+7),anchors=[(cx,cy),(cx,cy-128)])
 for fn in (T,E):
  cx,cy=fn((0,0));s.center((cx-66,cy),(cx+66,cy),anchors=[(cx,cy)]);s.center((cx,cy-66),(cx,cy+66),anchors=[(cx,cy)])
 for x in (26,174):mark(s,(x,315),(0,-1),'А')
 for y in (241,389):mark(s,(100,y),(-1,0),'Б')
 # Additional view from lower end, +Z viewing direction.
 s.line((185,195),(185,175),.3);s.arrow(185,175,0,-1);s.text(185,207,'В',7)
 notes=['1. X вправо, Y вверх на виде сверху.', '2. Лыски расположены:', '    нижняя по +X, верхняя по -Y.', '3. Границы выборок — от торцов;', '    цилиндрический пояс сохранён.', '4. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(405,296+9*i,q,3.5,False)
 form1(s,designation='СПУРВ.0312',name='Ролик с лысками',material='',scale='2:1',page_format='А2',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0312.step',ROOT/'SPURV-0312.pdf')
