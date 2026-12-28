from geometry import ROOT,views,SCRIPTS,closed_loops,R
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from centerlines import draw_center
def F(p):return (215+2*p[0],110-2*p[1])
def T(p):return (215+2*p[0],300-2*p[1])
def A(p):return (597+2*p[0],111-2*p[1])
def B(p):return (597+2*p[0],245-2*p[1])
def C(p):return (597+2*p[0],379-2*p[1])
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
def mark(s,angle,label):
 t=math.radians(angle);dx,dy=math.cos(t),-math.sin(t)
 center=(215,300)
 for sg in (-1,1):
  x,y=(center[0]+sg*146*dx,center[1]+sg*146*dy);nx,ny=dy,-dx
  s.line((x-3*dx,y-3*dy),(x+3*dx,y+3*dy),.8)
  s.line((x-9*nx,y-9*ny),(x,y),.3);s.arrow(x,y,nx,ny);s.text(x-17*nx,y-17*ny+1,label,7)
def polar(r,t):return (r*math.cos(math.radians(t)),r*math.sin(math.radians(t)))
def table(s,cols,y,rows,title,sz=3.5,dy=9):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+dy*i),(cols[-1],y+dy*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+dy*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0300 — Опора с рёбрами')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,a,b,c=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T)
 for i,(g,fn,lab) in enumerate(((a,A,'А–А'),(b,B,'Б–Б'),(c,C,'В–В'))):
  if mut!='no_hatch':hatching(s,g['section'],fn)
  outline(s,g['full'],fn);s.text(597,fn((0,0))[1]-90,lab if not(mut=='wrong_cut' and i==1) else 'Г–Г',7)
 s.vd(64,94,110,85,85,'8');s.hd(85,345,134,110,110,'⌀130')
 draw_center(s,(215,164),(215,436),anchors=[(215,300)],width=.3)
 draw_center(s,(79,300),(351,300),anchors=[(215,300)],width=.3)
 for angle,lab in ((45,'А'),(167.5,'Б'),(280,'В')):mark(s,angle,lab)
 # Clearly addressed rim geometry, and independent pad footprints at actual face edges.
 for angle,r,lab,bend,end in ((45,56,'I',(355,205),(390,205)),(167.5,56,'II',(63,262),(32,262)),(280,55,'III',(310,422),(350,422))):
  s.leader(T(polar(r,angle)),bend,end,lab)
 s.text(360,299,'X',4);s.text(221,163,'Y',4)
 s.leader(T((-20,11)),(170,252),(195,252),'П1')
 s.leader(T((22,9)),(260,260),(290,260),'П2')
 # Section coordinate labels are drawn outside solid, and refer to actual radial profile.
 for fn,rad,z,lab,bend,end in ((A,56,25,'I',(751,44),(781,44)),(B,56,30,'II',(751,174),(781,174)),(C,46,34,'III',(741,294),(781,294))):
  s.leader(fn((rad,z)),bend,end,lab)
 # Base interval dimensions anchored to actual common rim endpoints in front view.
 cols=(32,62,132,205,410);rows=[('Ребро','Начало','Конец','Координаты вершин (r; Z), мм'),
 ('I','15°','75°','(49;8) (56;8) (56;25) (49;25)'),
 ('II','135°','200°','(48;8) (56;8) (56;30) (52;30)'),
 ('III','245°','315°','(46;8) (55;8) (55;19) (51;19)'),
 ('','','','(51;34) (46;34)')]
 if mut=='wrong_rib':rows[2]=('II','135°','201°','(48;8) (56;8) (56;30) (52;30)')
 table(s,cols,466,rows,'Координатная схема рёбер',3.3)
 table(s,(32,78,144,210,270,330,410),536,[('Пояс','X0','Y0','L','B','Z верх.'),
 ('П1','-30','-11','20','22','20'),('П2','10','-9','24','18','24')],'Координаты плоских площадок, мм',3.5)
 notes=['1. Начало X, Y — центр основания;', '    Z=0 — его нижняя плоскость.', '2. Углы от +X против часовой', '    стрелки на виде сверху.', '3. Уклон II: 10,305°* от вертикали.', '4. *Размер для справок.', '5. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(652,465+9*i,q,3.5,False)
 form1(s,designation='СПУРВ.0300',name='Опора с рёбрами',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0300.step',ROOT/'SPURV-0300.pdf')
