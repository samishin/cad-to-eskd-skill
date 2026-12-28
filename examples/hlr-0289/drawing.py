from geometry import ROOT,views,SCRIPTS,closed_loops
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
def F(p):return (140+2*p[0],190-2*p[1])
def T(p):return (140+2*p[0],315-2*p[1])
def H(i,p):return ((380,640)[i]+2*p[0],140-2*p[1])
def R(i,p):return ((380,640)[i]+2*p[0],390-2*p[1])
def D(i,p):return ((105,300)[i]+5*(p[0]-22),500-5*(p[1]-(18,39.5)[i]))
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
def removed(s,lines,fn,mut=None):
 hatching(s,lines,fn,mut)
 for l in lines:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def full(s,g,fn,mut=None):
 hatching(s,g['section'],fn,mut);outline(s,g['full'],fn)
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),tip,.3);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+1,t,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def ray(a,r):q=math.radians(a);return (r*math.cos(q),r*math.sin(q))
def clipline(a,b,box):
 x,y,X,Y=box;dx,dy=b[0]-a[0],b[1]-a[1];t0,t1=0.,1.
 for p,q in ((-dx,a[0]-x),(dx,X-a[0]),(-dy,a[1]-y),(dy,Y-a[1])):
  if abs(p)<1e-10:
   if q<0:return
  elif p<0:t0=max(t0,q/p)
  else:t1=min(t1,q/p)
 if t0<t1:return ((a[0]+t0*dx,a[1]+t0*dy),(a[0]+t1*dx,a[1]+t1*dy))
def detail(s,g,i,mut=None):
 cx=(105,300)[i];z=(18,39.5)[i];root=(27,26)[i];m=(6,8)[i];w=(10,12)[i]
 fn=lambda q:D(i,q);box=(cx-4,462,cx+42,538)
 hatching(s,g['section'],fn,mut,box)
 for l in g['section']:
  for a,b in zip(l,l[1:]):
   if mut=='hide_undercut' and i==1 and min(a[0],b[0])>21.99 and max(a[0],b[0])<26.01 and abs(a[1]-b[1])>1:continue
   v=clipline(fn(a),fn(b),box)
   if v:s.line(*v,.6)
 # The artificial cropped limits are thin break lines; actual cavity is not closed by fake thick edges.
 for a,b in (((cx,462),(cx+42,462)),((cx,538),(cx+42,538)),((cx+42,462),(cx+42,538))):
  dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L
  path=[a]+[(a[0]+dx*k/8+nx*(.9 if k%2 else -.9),a[1]+dy*k/8+ny*(.9 if k%2 else -.9)) for k in range(1,8)]+[b]
  for aa,bb in zip(path,path[1:]):s.line(aa,bb,s.thin)
 # Actual mouth and undercut widths, no redundant slope.
 p1,p2=fn((22,z+m/2)),fn((22,z-m/2));q1,q2=fn((root,z+w/2)),fn((root,z-w/2))
 s.vd(cx-24,p1[1],p2[1],p1[0],p2[0],str(m)+'±0,1')
 s.vd(cx+62,q1[1],q2[1],q1[0],q2[0],str(w)+'±0,1' if mut!='wrong_root' or i==0 else '11±0,1')
 s.hd(p1[0],q1[0],442,p1[1],q1[1],str(root-22)+'±0,1')
 s.text(cx+20,427,('Д (5:1)','И (5:1)')[i],7)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0289 — Кольцо с канавками')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,a,b,c,d=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T)
 for i,g in enumerate((a,b)):
  if mut=='swap_sections':g=(b,a)[i]
  removed(s,g['section'],lambda p:H(i,p),mut);s.text((380,640)[i],42,['А–А','Б–Б'][i],7)
 for i,g in enumerate((c,d)):
  full(s,g,lambda p:R(i,p),mut);cx=(380,640)[i];s.center((cx,265),(cx,398),anchors=[(cx,270),(cx,390)]);s.text(cx,247,['В–В','Г–Г'][i],7)
 # Main dimensions. Actual base flat side prevents using overall width as flange diameter.
 s.hd(64,216,54,70,70,'⌀76±0,1');s.vd(35,70,190,64,52,'60±0,1');s.vd(251,172,190,224,224,'9±0,1')
 s.center((140,63),(140,198),anchors=[(140,190)])
 s.center((45,315),(235,315),anchors=[(140,315)]);s.center((140,220),(140,410),anchors=[(140,315)])
 # Main horizontal sections along true axial stations.
 for z,label in ((18,'А'),(39.5,'Б')):
  for x in (45,237):mark(s,(x,F((0,z))[1]),(0,1),label)
 # Radial full-section plane marks on true top view; look direction -normal.
 for theta,label in ((100,'В'),(200,'Г')):
  th=math.radians(theta);direction=(-math.sin(th),-math.cos(th))
  for r in (-100,100):mark(s,T(ray(theta,r/2)),direction,label)
 # Axis phase zero is physical flat. The flange circle diameter leader lands on true radial point.
 tip=T(ray(235,44));v=(math.cos(math.radians(235)),-math.sin(math.radians(235)));bend=(tip[0]+15*v[0],tip[1]+15*v[1]);s.leader(tip,bend,(bend[0]-36,bend[1]),'⌀88±0,1')
 s.leader(T((42,0)),(251,333),(286,333),'X=42±0,1')
 # Bore diameter via actual full cut through central bore; gabarit shown on main only.
 s.hd(336,424,258,270,270,'⌀44±0,1')
 for i,(angles,rad,g) in enumerate((((25,105),27,'Е'),((190,260),26,'Ж'))):
  cx=(380,640)[i];fn=lambda p:H(i,p)
  s.center((cx-84,140),(cx+84,140),anchors=[(cx,140)]);s.center((cx,56),(cx,224),anchors=[(cx,140)])
  s.text(cx+86,138,'+X',3.5)
  for j,theta in enumerate(angles):
   # True radial boundary, labeled in coordinate table; do not make a false physical edge to the center.
   p=fn(ray(theta,(22+rad)/2));q=fn(ray(theta,45))
   s.leader(p,q,(q[0]+(-20 if q[0]<cx else 20),q[1]),g+str(j+1) if mut!='swap_address' or i==0 else 'Е'+str(j+1))
 # Detail circles on actual meridian incl. mouth and root corners; actual Ra on floor from bore side.
 for i,(g,z,r,label) in enumerate(((c,18,27,'Д'),(d,39.5,26,'И'))):
  cx,cy=R(i,(24.5 if i==0 else 24,z));s.circle(cx,cy,14,.3)
  s.leader((cx,cy+14),(cx+35,cy+27),(cx+52,cy+27),label,arrow=False)
  rough(s,R(i,(r,z)),((390,337),(638,299))[i],('1,6','3,2')[i] if mut!='wrong_Ra' else '6,3')
  detail(s,g,i,mut)
 table(s,(489,525,573,621,669,719,830),427,[('Паз','Начало','Конец','Z центра','Разрез','Область'),('Е','25°±1°','105°±1°','18±0,1','В–В','Е1–Е2'),('Ж','190°±1°','260°±1°','39,5±0,1','Г–Г','Ж1–Ж2') if mut!='wrong_angle' else ('Ж','191°±1°','260°±1°','39,5±0,1','Г–Г','Ж1–Ж2')],'Угловые и осевые адреса канавок',3.5)
 notes=['1. Z от нижнего торца; +X — нормаль', '    к плоскости лыски. Угол против', '    часовой при взгляде сверху.', '2. Трапеции симметричны по Z центра.', '3. Ra указан на дне каждой канавки.', '4. Учебный лист. Не для производства.']
 for i,q in enumerate(notes):s.text(652,480+8.5*i,q,3.5,False)
 general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0289',name='Кольцо с канавками',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0289.step',ROOT/'SPURV-0289.pdf')
