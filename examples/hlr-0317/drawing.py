from geometry import ROOT,views,SCRIPTS,closed_loops,R
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def F(p):return (65+2*p[0],110-2*p[1])
def T(p):return (65+2*p[0],255-2*p[1])
def E(p):return (560+2*p[0],110-2*p[1])
def A(p):return (355+2*p[0],110-2*p[1])
def B(p):return (370+2*p[0],205-2*p[1])
def C(p):return (370+2*p[0],288-2*p[1])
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
 s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+1,t,7)
def table(s,cols,y,rows,title,sz=3.5,dy=9):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+dy*i),(cols[-1],y+dy*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+dy*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle('СПУРВ.0317 — Панель седловая')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,e,a,b,c=views(body) if view_data is None else view_data
 s.rect(20,5,589,415,.6)
 for g,fn in ((f,F),(t,T)):
  outline(s,g,fn)
 # Three true full sections; projection behind actual plane retained. Side view omitted if it repeats cut.
 for g,fn in ((a,A),(b,B),(c,C)):
  if mut!='no_hatch':hatching(s,g['section'],fn)
  outline(s,g['full'],fn)
 s.text(430,25,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(420,190,'Б–Б',7);s.text(420,233 if mut=='old_caption_overlap' else 219,'В–В',7)
 s.vd(38,155,255,65,65,'50')
 # Main overall gabarits are derived from actual curve and given geometry.
 s.hd(65,213,129,112,104,'74*')
 # The three actual inner radius leaders are radial to their real centers.
 q=math.sqrt(.5)
 s.leader(A((10+3*q,4-3*q)),(337,77) if mut=='old_radius_not_radial' else (345,72),(307,77) if mut=='old_radius_not_radial' else (315,72),'R3' if mut!='wrong_radius' else 'R4')
 s.leader(A((20-5*q,24+5*q)),(410,77),(437,77),'R5')
 s.leader(A((62+10*q,19+10*q)),(458,93),(432,93),'R10')
 # True normal thickness from the horizontal foot at z=-1/+1; arrows outside short interval.
 for y in (108,112):s.line((355,y),(329,y),.3)
 s.line((331,103),(331,123),.3);s.arrow(331,108,0,1);s.arrow(331,112,0,-1)
 s.dtext(329.2,119,'2' if mut!='wrong_thickness' else '3',True)
 # Physical trace A at Y=25 through entire continuous sheet; B/C normal sections at X=12/68.
 for x in (52,226):mark(s,(x,205),(0,1 if mut=='reverse_A' else -1),'А')
 for x,lab in ((89,'Б'),(201,'В')):
  for y in (142,268):mark(s,(x,y),(-1,0),lab)
 rows=[('Дуга','X центра, мм','Z центра, мм'),('R3','10','4'),('R5','20','24'),('R10','62','19')]
 if mut=='wrong_center':rows[3]=('R10','63','19')
 table(s,(32,88,174,260),298,rows,'Координатная схема центров дуг',3.5)
 s.text(32,345,'Торец лапы: X=0; правый торец: Z=3.',3.5,False)
 s.text(32,354,'А-А: Y=25; Б-Б: X=12; В-В: X=68.',3.5,False)
 notes=['1. X вправо, Z вверх; Y=0 на передней', '    плоскости. Z=0 на середине лапы.', '2. * Размер для справок.', '3. Учебный лист. Не для производства.']
 for i,z in enumerate(notes):s.text(405,329+7*i,z,3.5,False)
 form1(s,designation='СПУРВ.0317',name='Панель седловая',material='',scale='2:1',page_format='А2',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0317.step',ROOT/'SPURV-0317.pdf')
