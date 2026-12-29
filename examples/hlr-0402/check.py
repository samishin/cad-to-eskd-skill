import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
from geometry import views,make_model,validate_authority
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
def pos(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
class Probe:
 def __init__(self,p):
  self.p=p;self.paths=p.get_drawings();need(all((r.get('fill')is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in self.paths),'unsupported overpaint / masked physical ink');self.bins={};self.arrows=[];self.dots=[];self.checked=0;self.high_dpi_short_segments=0
  for dr in self.paths:
   w=(dr.get('width')or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in((a,b),(b,a)):self.bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f':
    if pts:self.arrows.append(pts)
    elif all(it[0]=='c'for it in dr['items']):self.dots.append(tuple(v/U for v in dr['rect']))
  self.pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);self.im=np.frombuffer(self.pix.samples_mv,dtype=np.uint8).reshape((self.pix.height,self.pix.stride));self.tr=p.get_texttrace()
 def exact(self,q,r,w):
  xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03)and eq(r,b,.03)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in self.bins.get((xx+dx,yy+dy),[]))
 def black(self,q,r=1):
  x,y=[round(v*U*4)for v in q];return self.im[y-r:y+r+1,x-r:x+r+1].min()<140
 def arr(self,q,d,big=False):
  ll=math.hypot(*d);d=(d[0]/ll,d[1]/ll);h=5.5 if big else 2.7;b=pos(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
  need(any(all(any(eq(a,v,.045)for v in row)for a in(q,pos(b,n,w),pos(b,n,-w)))for row in self.arrows),'actual directed arrow fill');need(self.black(pos(q,d,-.7)),'actual arrow ink')
 def tx(self,t,x,y,base=False,rot=False):
  hs=[r for r in self.tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
  for c in hs[0]['chars']:
   if chr(c[0]).isspace():continue
   px=self.p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected glyph physical ink');self.checked+=1
 def contour(self,rows,fn):
  count=dense=0
  for row in rows:
   a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
   if l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2) and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):row=[a,b]
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)<1e-8:continue
    q,r=fn(a),fn(b);need(self.exact(q,r,.6),('native contour exact address + physical scale',q,r));n=max(1,math.ceil(math.dist(q,r)));count+=1
    for j in range(n):
     pt=pos(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n)
     hit=self.black(pt,1 if math.dist(q,r)<.08 else 0)
     if not hit and .08<=math.dist(q,r)<=.2:
      # Physical subpixel cap: exact local 1200dpi center, no expanded low-res acceptance.
      x,y=pt;pix=self.p.get_pixmap(dpi=1200,clip=fitz.Rect((x-.3)*U,(y-.3)*U,(x+.3)*U,(y+.3)*U),colorspace=fitz.csGRAY,alpha=False)
      ix=int(x*1200/25.4)-pix.x;iy=int(y*1200/25.4)-pix.y
      hit=0<=ix<pix.width and 0<=iy<pix.height and pix.samples[iy*pix.stride+ix]<140;self.high_dpi_short_segments+=1
     need(hit,('actual black contour raster',q,r,j,n));dense+=1
  return count,dense
 def dim(self,q,r,t,rot=False):
  need(self.exact(q,r,.30),'actual dimension span');d=(r[0]-q[0],r[1]-q[1]);self.arr(q,(-d[0],-d[1]));self.arr(r,d)
  if rot:self.tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
  else:self.tx(t,(q[0]+r[0])/2,q[1]-1.6)
 def cut(self,q,out,d,t,xy):
  need(self.exact(pos(q,out,2.5),pos(q,out,-5.5),.8)and self.exact(pos(q,d,-13),q,.30),'actual cut stroke8 and outer offset2.5');self.arr(q,d,True);self.tx(t,*xy)
 def leader(self,q,el,end,t,dot=False):
  need(self.exact(q,el,.30)and self.exact(el,end,.30),'actual addressed leader')
  if dot:need(any(eq(v,(q[0]-.6,q[1]-.6,q[0]+.6,q[1]+.6),.04)for v in self.dots)and self.black(q),'actual position dot')
  else:self.arr(q,(q[0]-el[0],q[1]-el[1]))
  self.tx(t,(el[0]+end[0])/2,el[1]-1.5)
 def table(self,cols,y,rows,dy=11):
  for i in range(len(rows)+1):need(self.exact((cols[0],y+i*dy),(cols[-1],y+i*dy),.30),'actual table row')
  for x in cols:need(self.exact((x,y),(x,y+dy*len(rows)),.30),'actual table column')
  for i,row in enumerate(rows):
   for j,t in enumerate(row):self.tx(t,(cols[j]+cols[j+1])/2,y+8+dy*i)
 def axes(self,a,b,c,solid=False):
  from centerlines import center_segments
  for q,r in center_segments(a,b,anchors=c if isinstance(c,list)else[c],solid=solid):need(self.exact(q,r,.30),'actual addressed centreline')
def segdata(rows):
 a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
def md(q,dat):
 a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
def segs(rows):return[(a,b)for row in rows for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8]
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def accurate_area(s):
 p=GProp_GProps();er=BRepGProp.SurfaceProperties_s(s.wrapped,p,1e-10,False);need(er<1e-8,'adaptive section area convergence');return p.Mass()
def accurate_volume(s):
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-12,True,False);need(er<1e-8,'adaptive volume convergence');return p.Mass()
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid integral body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':9,'CYLINDER':5,'EXTRUSION':1},'true cylinders planes and exact ellipse extrusion')
 vol=PROOF['nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<1e-5,'independent exact nominal volume with adaptive quadrature')
 P=PROOF['independent_analytic_geometry']['circle_overlap_area_P'];Q=PROOF['independent_analytic_geometry']['ellipse_overlap_area_Q'];xq=PROOF['independent_analytic_geometry']['Q_intersection_x'];yq=math.sqrt(324-xq*xq);xp=(324+324-25)/36;yp=math.sqrt(324-xp*xp)
 aP=5*(2*math.pi-2*math.acos((xp-18)/5))
 theta=math.acos((xq+18)/4);nodes,weights=np.polynomial.legendre.leggauss(100)
 aQ=theta*sum(w*math.sqrt(16*math.sin(theta*(t+1)/2)**2+36*math.cos(theta*(t+1)/2)**2)for t,w in zip(nodes,weights))
 central_area=2*math.pi*18*40-12*2*18*(math.acos(xp/18)+math.acos(-xq/18))
 cy=[];central=None;pf=None
 for key,r,loc,lo,hi,area in [('lower_neck',10,(0,0),0,16,2*math.pi*10*16),('central',18,(0,0),16,56,central_area),('upper_neck',12,(0,0),56,70,2*math.pi*12*14),('P',5,(18,0),22,34,12*aP),('H',3,(2,-1),0,6,2*math.pi*3*6)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'unique actual addressed cylinder');f=fs[0];c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location().Coord();b=f.BoundingBox()
  need(eq(p[:2],loc)and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((b.zmin,b.zmax),(lo,hi))and abs(accurate_area(f)-area)<1e-5,'actual cylinder addressed axis radius extent and clipped area')
  if key=='central':central=f
  elif key=='P':pf=f
  else:
   circles=[BRepAdaptor_Curve(e.wrapped).Circle()for e in f.Edges()if e.geomType()=='CIRCLE'];need(len(circles)==2 and eq(sorted(q.Location().Z()for q in circles),(lo,hi))and all(eq(q.Location().Coord()[:2],loc)and abs(q.Radius()-r)<1e-8 for q in circles),'two true full circle boundaries')
  cy.append({'feature':key,'axis':c.Axis().Direction().Coord(),'location':p,'radius':r,'extent':[lo,hi],'actual_area':accurate_area(f)})
 f=[f for f in s.Faces()if f.geomType()=='EXTRUSION'][0];ad=BRepAdaptor_Surface(f.wrapped);c=ad.BasisCurve().Ellipse();need(eq((c.MajorRadius(),c.MinorRadius()),(6,4))and eq(c.Location().Coord()[:2],(-18,0))and abs(abs(c.XAxis().Direction().Y())-1)<1e-8 and abs(abs(ad.Direction().Z())-1)<1e-8 and abs(f.Area()-12*aQ)<1e-5,'true analytical ellipse semiaxes orientation/center and partial extrusion area')
 # True clipped terminal arcs and their exact vertical common edges on outer cylinder.
 boundaries=[]
 for key,ff,ty,xx,yy,z0,z1,arc in [('P',pf,'CIRCLE',xp,yp,22,34,aP),('Q',f,'ELLIPSE',xq,yq,39,51,aQ)]:
  ends=[e for e in ff.Edges()if e.geomType()==ty];need(len(ends)==2,'two true partial terminal arcs')
  for edge in ends:
   pts=[edge.startPoint().toTuple(),edge.endPoint().toTuple()];z=pts[0][2]
   need(any(abs(z-t)<1e-8 for t in (z0,z1))and all(abs(p[0]-xx)<1e-8 and abs(abs(p[1])-yy)<1e-8 and abs(p[2]-z)<1e-8 for p in pts)and abs(edge.Length()-arc)<1e-5,'actual partial curve endpoints and length')
   ca=BRepAdaptor_Curve(edge.wrapped)
   if key=='P':q=ca.Circle();need(eq(q.Location().Coord(),(18,0,z))and abs(q.Radius()-5)<1e-8,'actual partial circular boundary')
   else:q=ca.Ellipse();need(eq(q.Location().Coord(),(-18,0,z))and eq((q.MajorRadius(),q.MinorRadius()),(6,4))and abs(abs(q.XAxis().Direction().Y())-1)<1e-8,'actual partial ellipse boundary')
   floor=[g for g in s.Faces()if g.geomType()=='PLANE'and any(e.isSame(edge)for e in g.Edges())];need(len(floor)==1,'actual shared end plane edge')
  sides=[e for e in ff.Edges()if e.geomType()!=ty];need(len(sides)==2,'two actual common vertical edges')
  err=0
  for e in sides:
   need(any(q.isSame(e)for q in central.Edges()),'actual shared central-cylinder topology');a=e.startPoint().toTuple();b=e.endPoint().toTuple();need(eq(sorted([a[2],b[2]]),(z0,z1))and abs(a[0]-xx)<1e-8 and abs(abs(a[1])-yy)<1e-8 and eq(a[:2],b[:2]),'actual independent intersection endpoints')
   if e.geomType()=='BSPLINE':
    bs=BRepAdaptor_Curve(e.wrapped).BSpline();need(not bs.IsRational()and all(eq(bs.Pole(j).Coord()[:2],a[:2],1e-8)for j in range(1,bs.NbPoles()+1)) and all(abs(bs.Pole(j).Z()-(bs.Pole(1).Z()+(j-1)*(bs.Pole(bs.NbPoles()).Z()-bs.Pole(1).Z())/(bs.NbPoles()-1)))<1e-8 for j in range(1,bs.NbPoles()+1)),'actual polynomial collinear control poles, not approximation of curve')
   pp=[e.positionAt(i/120).toTuple()for i in range(121)];err=max(err,max(math.dist(a[:2],p[:2])for p in pp));need(err<1e-8 and abs(e.Length()-(z1-z0))<1e-8,'actual shared edge strictly collinear')
  boundaries.append({'feature':key,'actual_arc_type':ty,'partial_terminal_arc_length':arc,'side_edge_types':[e.geomType()for e in sides],'actual_shared_central_edges':2,'max_side_edge_xy_residual':err})
 err=ner=0;cnt=0
 for u in np.linspace(ad.FirstUParameter(),ad.LastUParameter(),121):
  for v in np.linspace(ad.FirstVParameter(),ad.LastVParameter(),7):
   x,y,z=ad.Value(float(u),float(v)).Coord();err=max(err,abs(((x+18)/4)**2+(y/6)**2-1));n=np.array([(x+18)/16,y/36,0]);n/=np.linalg.norm(n);nn=np.array(f.normalAt(V(x,y,z)).toTuple());ner=max(ner,abs(abs(np.dot(n,nn))-1));cnt+=1
 need(err<1e-8 and ner<1e-8,'actual analytic partial ellipse and normal')
 planes=[]
 for key,z,ar,n in [('bottom',0,91*math.pi,(0,0,-1)),('lower_step',16,224*math.pi,(0,0,-1)),('upper_step',56,180*math.pi,(0,0,1)),('top',70,144*math.pi,(0,0,1)),('H_floor',6,9*math.pi,(0,0,-1)),('P_lower',22,P,(0,0,1)),('P_upper',34,P,(0,0,-1)),('Q_lower',39,Q,(0,0,1)),('Q_upper',51,Q,(0,0,-1))]:
  fs=[f for f in s.Faces()if f.geomType()=='PLANE'and abs(f.Center().z-z)<1e-8 and abs(accurate_area(f)-ar)<1e-5 and eq(f.normalAt().toTuple(),n)];need(len(fs)==1,'actual addressed partial terminal plane or floor '+key)
  if key=='H_floor':need(eq(fs[0].Center().toTuple(),(2,-1,6)),'H floor address')
  planes.append({'feature':key,'z':z,'actual_area':accurate_area(fs[0]),'center':fs[0].Center().toTuple(),'normal':n})
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('independent source witness',q['xyz']))
 # Independent exact circular and elliptical chord arithmetic for axial section areas.
 def area_y(y):
  w=lambda r:2*math.sqrt(r*r-y*y);r=math.sqrt(324-y*y)
  return 16*w(10)+40*w(18)+14*w(12)-12*(r-18+math.sqrt(25-y*y))-12*(r-18+4*math.sqrt(1-y*y/36))-6*2*math.sqrt(9-(y+1)**2)
 nominal=[area_y(0),area_y(-1),math.pi*324-P,math.pi*324-Q]
 actual=[]
 for p,n in [((0,0,35),(0,1,0)),((0,-1,35),(0,1,0)),((0,0,28),(0,0,1)),((0,0,45),(0,0,1))]:
  q=s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n)));actual.append(accurate_area(q));need(len(q.Faces())==1,'actual single material section')
 need(eq(actual,nominal,1e-5),'true section areas independently integrated')
 return s,views(s),{'faces':15,'actual_cylinders':cy,'actual_planar_faces':planes,'actual_partial_boundaries':boundaries,'actual_elliptical_extrusion':{'semiaxes_XY':[4,6],'actual_center':c.Location().Coord(),'actual_samples':cnt,'max_equation_residual':err,'max_normal_dot_error':ner,'true_partial_ellipse_edges':2,'direct_surface_area':f.Area(),'adaptive_area_diagnostic':accurate_area(f)},'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal}
F=lambda q:(100+2*q[0],265-2*q[1]);S1=lambda q:(360+2*q[0],265-2*q[1]);S2=lambda q:(230+2*q[0],265-2*q[1]);T=lambda q:(100+2*q[0],365-2*q[1]);D=lambda q:(100+2*q[0],62-2*q[1]);A=lambda q:(500+2*q[0],265-2*q[1]);B=lambda q:(640+2*q[0],265-2*q[1]);C=lambda q:(500+2*q[0],365-2*q[1]);E=lambda q:(640+2*q[0],365-2*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0402',name='Вал учебный с круговой и эллиптической открытыми выборками',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0402');z=Probe(p)
  for q,r,t,rot in[((40,125),(40,265),'70',True),((76,111),(124,111),'⌀24',False),((80,278),(120,278),'⌀20',False),((64,290),(136,290),'⌀36',False),((644,253),(644,265),'6',True)]:z.dim(q,r,t,rot)
  for a,b in [((76,125),(38,125)),((80,265),(38,265)),((76,125),(76,109)),((124,125),(124,109)),((80,265),(80,280)),((120,265),(120,280)),((64,233),(64,292)),((136,233),(136,292)),((650,253),(642,253)),((650,265),(642,265))]:
   need(z.exact(a,b,.30),'actual feature extension address')
   for k in(.25,.5,.75):need(z.black(pos(a,(b[0]-a[0],b[1]-a[1]),k)),'actual extension raster')
  z.leader(C((13,0)),(555,321),(590,321),'P: R5');z.leader(E((-14,0)),(585,414),(555,414),'Q: 8×12')
  c=D((2,1));u=(math.sqrt(.5),-math.sqrt(.5));q=pos(c,u,6);el=pos(c,u,32);z.leader(q,el,(160,el[1]),'H: ⌀6')
  for q,out,xy in[((54,365),(-1,0),(44,382)),((146,365),(1,0),(158,382))]:z.cut(q,out,(0,-1),'А',xy)
  for q,out,xy in[((54,60),(-1,0),(44,44)),((146,60),(1,0),(158,78))]:z.cut(q,out,(0,1),'Б',xy)
  for yy,tag in[(209,'В'),(175,'Г')]:
   for q,out,xy in[((54,yy),(-1,0),(30,yy+18)),((146,yy),(1,0),(158,yy+18))]:z.cut(q,out,(0,1),tag,xy)
  need(z.exact((158,141),(145,141),.30),'actual separate sight arrow shaft');z.arr((145,141),(-1,0),True);z.tx('Д',161,134)
  for t,x,y in [('Д',360,111),('А-А',500,111),('Б-Б',640,111),('В-В',500,312),('Г-Г',640,312)]:z.tx(t,x,y)
  from centerlines import center_segments
  axis_strokes=0
  def axis(a,b,anchors):
   nonlocal axis_strokes
   rows=center_segments(a,b,anchors=anchors)
   for q,r in rows:
    need(z.exact(q,r,.30),'actual addressed centreline segment width')
    for t in(.25,.5,.75):need(z.black(pos(q,(r[0]-q[0],r[1]-q[1]),t)),'actual physical centreline ink')
   axis_strokes+=len(rows)
   need(len(rows)>1,'actual dash-dot axis pattern')
  for fn in(F,S1,S2,A):
   c=fn((0,0));top=fn((0,70));axis((c[0],c[1]+3),(top[0],top[1]-3),[c,top])
  for fn in(T,D,C,E):
   c=fn((0,0));sz=40;aa=[c]+([fn((18,0))]if fn is C else[fn((-18,0))]if fn is E else[]);axis((c[0]-sz,c[1]),(c[0]+sz,c[1]),aa);axis((c[0],c[1]-sz),(c[0],c[1]+sz),[c])
  c=D((2,1));axis((c[0]-10,c[1]),(c[0]+10,c[1]),[c]);axis((c[0],c[1]-10),(c[0],c[1]+10),[c])
  for fn,xy,sz in[(C,(18,0),14),(E,(-18,0),16)]:
   c=fn(xy);axis((c[0],c[1]-sz),(c[0],c[1]+sz),[c])
  z.table((190,230,270,314),344,[('Z1','Z2','⌀'),('0','16','20'),('16','56','36'),('56','70','24')])
  z.table((190,225,270,310,365),413,[('Эл.','X','Y','Z'),('P','18','0','22–34'),('Q','-18','0','39–51'),('H','2','-1','0–6')])
  for tx,y in [('Наружные ступени, мм',334),('Координаты центров и уровни, мм',403),('Начало — центр нижнего торца.',469),('X вправо, Y вверх на виде сверху.',478),('Z от нижней плоскости.',487)]:z.tx(tx,190,y,True)
  for tx,y in [('P — открытая круговая выборка R5.',436),('Q — открытая эллиптическая выборка.',445),('   Полные оси X8, Y12.',454),('В-В: Z28; Г-Г: Z45.',463),('H — отдельное глухое отверстие.',472)]:z.tx(tx,480,y,True)
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn)in enumerate(zip(gs,(F,S1,S2,T,D,A,B,C,E))):
   rows=g['sharp']+g['silhouette']if i<5 else g['full']['sharp']+g['full']['silhouette']+g['section']
   aa,bb=z.contour(rows,fn);counts.append(aa);dense+=bb
  for g,fn,co,ai in[(gs[5],A,0,1),(gs[6],B,-1,1),(gs[7],C,28,2),(gs[8],E,45,2)]:
   full=g['full'];sd=segdata(segs(g['section']));fd=segdata(segs(g['section'])+segs(full['sharp']+full['silhouette']));rr=[]
   for a,b in segs(full['sharp']+full['silhouette']):
    for t in(.25,.5,.75):
     q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(q,sd)>.4:rr.append(fn(q))
   need(all(z.black(q)for q in rr),'actual rear-only ink');cnt=[0,0];ink=[0,0]
   for x in np.arange(-19.3,19.3,.77):
    for y in np.arange(-19.3 if ai==2 else .3,19.3 if ai==2 else 70,.67):
     xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/2
     if md((x,y),fd)<.26 or ai==1 and not 0<y<70:continue
     j=int(s.isInside(V(x,co,y)if ai==1 else V(x,y,co),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch',co,cnt,ratio));h.append({'rear_only':len(rr),'sample_counts':cnt,'ratios':ratio})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'short_segment_1200dpi_exact_center_checks':z.high_dpi_short_segments,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':9,'actual_cut_arrows':8,'actual_sight_arrows':1,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'actual_centerline_segments':axis_strokes,'actual_extension_segments':10,'actual_extension_raster_samples':30,'selected_glyph_1200dpi':z.checked,'aux':aux}
def main():
 step=ROOT/'SPURV-0402.step';pdf=ROOT/'SPURV-0402.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_BRep_section_areas_mm2'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_both_scallops','swap_P_Q_axial_bands','rotate_P_90','rotate_Q_90','shift_H','P_wrong_depth','Q_wrong_depth','P_r_changed','Q_axes_wrong','Q_rotation_without_center_rotation','P_through_axial','Q_through_axial','H_through','H_wrong_floor','missing_P','missing_Q','missing_H'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid()and len(q.Solids())==1,'actual new valid mutant')
   if mode in PROOF['same_volume_mutations']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<1e-5,'actual equal-volume address trap')
    probes=PROOF['same_volume_mutations'][mode]['changed_address_probes']
    for w in probes:need(bool(q.isInside(V(*w['xyz']),1e-8))==w['mutated'],('actual source addressed equal-volume mutant',mode,w))
    same[mode]={'delta_mm3':delta,'actual_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_length','wrong_d','wrong_P_r','wrong_Q_axes','wrong_H_d','wrong_H_depth','wrong_Q_center','wrong_note','wrong_caption','wrong_station','reverse_А','reverse_Б','reverse_В','reverse_Г','reverse_sight','bad_offset','short_stroke','solid_axis','wrong_axis_address','wrong_scale_E','missing_rear_E','missing_hatch_C'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(64,231,75,235)),('masked_cut',(52,207,56,211)),('masked_dimension',(38,170,42,183)),('masked_axis',(99,190,101,198)),('masked_table',(200,349,222,354)),('masked_sight',(144,140,147,142))]:
   f=td/'bad.pdf'
   with fitz.open(str(pdf))as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(name,lambda:check_pdf(f,s,g))
  for mode in ('material_invent','tolerance_invent','roughness_invent','load_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['roughness']=3.2
   if mode=='load_invent':raw['unknown_fields']['load']=123
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact fresh PDF replay')
 report={'status':'pass','designation':'СПУРВ.0402','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger exact center; if [0.08,0.2] mm segment fails coarse quantized center, require exact local 1200dpi center, no expanded radius.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
