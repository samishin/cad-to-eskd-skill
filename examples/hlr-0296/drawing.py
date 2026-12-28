from geometry import ROOT,views,SCRIPTS,closed_loops
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
from centerlines import draw_center
def F(p):return (95+2*p[0],125-2*p[1])
def T(p):return (95+2*p[0],345-2*p[1])
def E(p):return (650+2*p[0],125-2*p[1])
def A(p):return (95+2*p[0],480-2*p[1])
def B(p):return (450+2*p[0],480-2*p[1])
def D(p):return (715+10*(p[0]-39),315-10*(p[1]-38))
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,lines,fn,mut=None,box=None):
 path=s.c.beginPath()
 for line in closed_loops(lines):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if mut=='no_hatch':return
 s.c.saveState()
 if box:
  x,y,X,Y=box;clip=s.c.beginPath();clip.rect(*s.p(x,Y),(X-x)*U,(Y-y)*U);s.c.clipPath(clip,stroke=0,fill=0)
 s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
 s.c.restoreState()
def full(s,g,fn,mut=None):
 hatching(s,g['section'],fn,mut);outline(s,g['full'],fn)
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),tip,.3);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+1,t,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def clipline(a,b,box):
 x,y,X,Y=box;dx,dy=b[0]-a[0],b[1]-a[1];t0,t1=0.,1.
 for p,q in ((-dx,a[0]-x),(dx,X-a[0]),(-dy,a[1]-y),(dy,Y-a[1])):
  if abs(p)<1e-10:
   if q<0:return
  elif p<0:t0=max(t0,q/p)
  else:t1=min(t1,q/p)
 if t0<t1:return ((a[0]+t0*dx,a[1]+t0*dy),(a[0]+t1*dx,a[1]+t1*dy))
def detail(s,g,mut=None):
 box=(670,296,745,360);hatching(s,g['section'],D,mut,box)
 for l in g['section']:
  for a,b in zip(l,l[1:]):
   if mut=='hide_chamfer' and abs(a[0]-b[0])>1 and abs(a[1]-b[1])>1:continue
   v=clipline(D(a),D(b),box)
   if v:s.line(*v,.6)
 # Only the actual material crop limits are marked thin broken. No fake closing edge in void.
 for a,b in (((670,315),(670,360)),((670,360),(715,360))):
  dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L
  path=[a]+[(a[0]+dx*k/8+nx*(.9 if k%2 else -.9),a[1]+dy*k/8+ny*(.9 if k%2 else -.9)) for k in range(1,8)]+[b]
  for aa,bb in zip(path,path[1:]):s.line(aa,bb,s.thin)
 # ГОСТ2.307 Fig.56: actual size line between chamfer end coordinates, no free callout.
 p,q=D((37.5,38)),D((39,36.5));y=278
 for a in (p,q):s.line(a,(a[0],y-2),s.thin)
 s.line((p[0]-6,y),(q[0]+37,y),s.thin);s.arrow(p[0],y,1,0);s.arrow(q[0],y,-1,0)
 s.text(q[0]+20,y-1.6,'1,5×45°' if mut!='wrong_chamfer' else '2×45°')
 s.text(710,254,'В (10:1)',7)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0296 — Плита с бобышкой')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,e,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T);outline(s,e,E)
 full(s,a,A,mut);full(s,b,B,mut);s.text(235,391,'А–А' if mut!='wrong_section' else 'Б–Б',7);s.text(540,391,'Б–Б',7)
 # All dimensions from real plate edges or actual section floors.
 s.hd(95,375,367,345,345,'140±0,1');s.vd(59,165,345,95,95,'90±0,1');s.vd(70,97,125,95,95,'14±0,1')
 s.vd(398,49,97,310,375,'24±0,1');s.vd(398,464,480,341,375,'8±0,1')
 # Boss axis and face diameter; actual arc from projected uncut -Y outer surface.
 cx,cy=T((85,48));s.center((cx-60,cy),(cx+60,cy),anchors=[(cx,cy)]);draw_center(s,(cx,cy-60),(cx,cy+60),anchors=[(cx,cy)],width=.3,break_boxes=[(252,283,278,289)])
 s.center((265,42),(265,103),anchors=[(265,49),(265,97)]);s.center((554,42),(554,103),anchors=[(554,49),(554,97)])
 tip=T((85,22));bend=(265,313);s.leader(tip,bend,(302,313),'⌀52±0,1')
 rough(s,F((59,30)),(181,54),'3,2')
 rough(s,A((90,8)),(250,434),'1,6' if mut!='wrong_Ra' else '3,2')
 # Physical two cutting planes: A at y49, B at x83.
 for x in (82,388):mark(s,(x,T((0,49))[1]),(0,-1),'А')
 for y in (151,354):mark(s,(T((83,0))[0],y),(-1,0),'Б')
 # Actual partial chamfer opening endpoints (outer bevel edge); direct length dimension.
 p,q=T((75,37.5)),T((91,37.5));s.hd(p[0],q[0],290,p[1],q[1],'16±0,1')
 # Top polygon vertex addressing (authorial coordinate table not normative hole table).
 pts=[(68,39),(101,39),(112,43),(123,43),(123,55),(112,55),(101,59),(68,59),(62,53),(62,45)]
 el=[(222,275),(306,276),(321,272),(354,266),(354,216),(326,214),(301,204),(228,203),(203,223),(203,259)]
 for i,(p,bend) in enumerate(zip(pts,el),1):
  tip=T(p);end=(bend[0]+(-14 if bend[0]<265 else 14),bend[1])
  s.leader(tip,bend,end,str(i if mut!='swap_vertex' or i!=3 else 4),3.5)
 s.text(450,147,'Центр бобышки: X=85±0,1; Y=48±0,1.',3.8,False)
 s.text(450,157,'Координаты от левого и нижнего краёв.',3.8,False)
 rows=[('Вершина','X, мм','Y, мм')]+[(str(i),str(x)+'±0,1',str(y)+'±0,1') for i,(x,y) in enumerate(pts,1)]
 if mut=='wrong_vertex':rows[3]=('3','113±0,1','43±0,1')
 table(s,(450,510,580,650),177,rows,'Координатная схема паза',3.5)
 # Actual local chamfer detail from the B-B section, clearly bound.
 cx,cy=B((38.25,37.25));s.circle(cx,cy,9,.3);s.leader((cx,cy-9),(cx-28,cy-17),(cx-45,cy-17),'В',arrow=False)
 detail(s,b,mut)
 notes=['1. Ноль Z — нижняя плоскость плиты.', '2. Паз глухой, с выходом на ступень', '    только со стороны +X.', '3. Фаска только на участке от X=75±0,1.', '    Размер ±0,1; угол ±1°.', '4. Ra 1,6 — дно паза; Ra 3,2 — цилиндр.', '5. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(652,464+9*i,q,3.5,False)
 general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0296',name='Плита с бобышкой',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0296.step',ROOT/'SPURV-0296.pdf')
