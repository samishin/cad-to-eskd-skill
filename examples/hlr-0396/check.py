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
  self.p=p;self.paths=p.get_drawings();need(all((r.get('fill')is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in self.paths),'unsupported overpaint / masked physical ink');self.bins={};self.arrows=[];self.dots=[];self.checked=0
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
    for j in range(n):need(self.black(pos(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),'actual black contour raster');dense+=1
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
STATIONS=[(0,4,-2,9),(12,4,-2,9),(20,0,0,16),(50,0,0,16),(59,-3,4,10),(76,-3,4,10)]
def outer(z):
 for a,b in zip(STATIONS,STATIONS[1:]):
  if a[0]-1e-8<=z<=b[0]+1e-8:
   dz=b[0]-a[0];u=(z-a[0])/dz;return tuple(a[i]+u*(b[i]-a[i])for i in(1,2,3))
 raise ValueError(z)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':7,'CYLINDER':5,'BSPLINE':2},'true cylinders planes and two nonfaceted ruled spline surfaces')
 vol=PROOF['nominal_volume_mm3'];need(abs(accurate_volume(s)-vol)<.0002,'independent nominal volume with numerical loft bound')
 surfaces=[];station_e=[]
 for z0,z1,c0,c1 in [(12,20,(4,-2,9),(0,0,16)),(50,59,(0,0,16),(-3,4,10))]:
  fs=[f for f in s.Faces()if f.geomType()=='BSPLINE'and abs(f.BoundingBox().zmin-z0)<1e-5 and abs(f.BoundingBox().zmax-z1)<1e-5];need(len(fs)==1,'addressed true BRep ruled transition');f=fs[0];ad=BRepAdaptor_Surface(f.wrapped);surf=ad.BSpline();d=np.array(c1,dtype=float)-np.array(c0,dtype=float);d/=z1-z0;err=ner=0;cnt=0
  need((surf.UDegree(),surf.VDegree(),surf.NbVPoles(),surf.NbUPoles())==(2,1,2,6),'actual exact rational quadratic circle and linear ruled direction')
  # Rational periodic circle control polygon: alternating exact weights 1 and 1/2, identical weights at both horizontal stations.
  for i in range(1,7):
   w=surf.Weight(i,1);need(abs(w-(1 if i%2 else .5))<1e-10 and abs(w-surf.Weight(i,2))<1e-10,'actual rational-circle weight identity')
   p0,p1=[np.array(surf.Pole(i,j).Coord())for j in(1,2)]
   q0=(p0[:2]-np.array(c0[:2]))/c0[2];q1=(p1[:2]-np.array(c1[:2]))/c1[2]
   need(abs(p0[2]-z0)<1e-8 and abs(p1[2]-z1)<1e-8 and np.linalg.norm(q0-q1)<1e-8 and np.linalg.norm(q0-(1 if i%2 else 2)*np.array([math.cos((i-1)*math.pi/3),math.sin((i-1)*math.pi/3)]))<1e-8,'actual equal-azimuth homogeneous circular control polygon')

  for u in np.linspace(ad.FirstUParameter(),ad.LastUParameter(),121):
   for v in np.linspace(ad.FirstVParameter(),ad.LastVParameter(),9):
    x,y,z=ad.Value(float(u),float(v)).Coord();cx,cy,r=np.array(c0)+(z-z0)*d
    err=max(err,abs(math.hypot(x-cx,y-cy)-r));n=np.array([x-cx,y-cy,-(x-cx)*d[0]-(y-cy)*d[1]-r*d[2]]);n/=np.linalg.norm(n);nn=np.array(f.normalAt(V(x,y,z)).toTuple());ner=max(ner,abs(abs(np.dot(n,nn))-1));cnt+=1
  need(err<1e-8 and ner<1e-8,'real surface circular interpolation and normal')
  # Both boundary edges must actually be shared with the correct cylindrical face.
  rims=[]
  for zz,cc in ((z0,c0),(z1,c1)):
   ed=[e for e in f.Edges()if abs(e.BoundingBox().zmin-zz)<1e-5 and abs(e.BoundingBox().zmax-zz)<1e-5];need(len(ed)==1,'one true boundary edge');edge=ed[0];cyf=[g for g in s.Faces()if g.geomType()=='CYLINDER'and any(k.isSame(edge)for k in g.Edges())];need(len(cyf)==1,'actual shared topological cylinder edge');cyl=BRepAdaptor_Surface(cyf[0].wrapped).Cylinder();need(eq(cyl.Location().Coord()[:2],cc[:2])and abs(cyl.Radius()-cc[2])<1e-8,'shared cylinder center radius')
   ca=BRepAdaptor_Curve(edge.wrapped)
   if edge.geomType()=='CIRCLE':need(eq(ca.Circle().Location().Coord(),(*cc[:2],zz))and abs(ca.Circle().Radius()-cc[2])<1e-8,'analytic circle boundary')
   else:
    need(edge.geomType()=='BSPLINE','no approximate boundary polyline');bb=ca.BSpline();need(bb.Degree()==2 and bb.IsRational()and bb.NbPoles()==6,'exact rational quadratic circular boundary')
    for j in range(1,7):
     need(abs(bb.Weight(j)-(1 if j%2 else .5))<1e-10,'rational boundary weight');pt=np.array(bb.Pole(j).Coord());need(abs(pt[2]-zz)<1e-8 and np.linalg.norm((pt[:2]-np.array(cc[:2]))/cc[2]-(1 if j%2 else 2)*np.array([math.cos((j-1)*math.pi/3),math.sin((j-1)*math.pi/3)]))<1e-8,'rational boundary true circle control point')
   er=max(abs(math.hypot(p.x-cc[0],p.y-cc[1])-cc[2])for p in (edge.positionAt(j/360)for j in range(361)));need(er<1e-8,'actual boundary radial residual');rims.append({'z':zz,'actual_type':edge.geomType(),'shared_cylinder':True,'radial_residual':er})
  surfaces.append({'z_range':[z0,z1],'actual_surface_type':'BSPLINE','degree':[surf.UDegree(),surf.VDegree()],'rational':[surf.IsURational(),surf.IsVRational()],'actual_samples':cnt,'actual_boundaries':rims,'max_radius_residual':err,'max_normal_dot_error':ner})
  for z in np.linspace(z0+.3,z1-.3,7):
   face=s.intersect(cq.Face.makePlane(200,200,V(0,0,float(z)),V(0,0,1)));ed=face.Edges();need(len(ed)==1,'one horizontal true circle intersection curve');actual=ed[0];cx,cy,r=np.array(c0)+(z-z0)*d;pts=[actual.positionAt(j/360).toTuple()for j in range(361)];er=max(abs(math.hypot(x-cx,y-cy)-r)for x,y,zz in pts);need(er<1e-5 and max(abs(zz-z)for x,y,zz in pts)<1e-7 and abs(accurate_area(face)-math.pi*r*r)<.001,('actual true horizontal section circle invariant',z,er,max(abs(zz-z)for x,y,zz in pts),face.Area()-math.pi*r*r))
   station_e.append({'z':float(z),'actual_curve_type':actual.geomType(),'center':[cx,cy],'radius':r,'actual_samples':361,'max_radius_residual':er,'area':accurate_area(face)})
 cy=[]
 for key,r,loc,direction,lo,hi,axis,area in [('lower_neck',9,(4,-2),(0,0,1),0,12,2,2*math.pi*9*12),('central',16,(0,0),(0,0,1),20,50,2,2*math.pi*16*30-12*2*16*math.acos(13/16)),('upper_neck',10,(-3,4),(0,0,1),59,76,2,2*math.pi*10*17),('H',3,(4,-2),(0,0,1),0,6,2,2*math.pi*3*6),('K',2,(0,34),(1,0,0),9,13,0,2*math.pi*2*4)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-7];need(len(fs)==1,'unique actual cylinder');f=fs[0];c=BRepAdaptor_Surface(f.wrapped).Cylinder();p=c.Location().Coord();b=f.BoundingBox();need(eq(tuple(p[i]for i in range(3)if i!=axis),loc)and abs(abs(np.dot(c.Axis().Direction().Coord(),direction))-1)<1e-8 and eq(((b.xmin,b.ymin,b.zmin)[axis],(b.xmax,b.ymax,b.zmax)[axis]),(lo,hi))and abs(f.Area()-area)<1e-4,'actual addressed cylinder and extent');cy.append({'feature':key,'axis':c.Axis().Direction().Coord(),'location':p,'radius':r,'extent':[lo,hi]})
 for p0,ar,n in [((4,-2,6),9*math.pi,(0,0,-1)),((9,0,34),4*math.pi,(1,0,0)),((13,0,34),24*math.sqrt(87)-4*math.pi,(1,0,0))]:
  need(sum(f.geomType()=='PLANE'and eq(f.Center().toTuple(),p0)and abs(f.Area()-ar)<1e-5 and eq(f.normalAt().toTuple(),n)for f in s.Faces())==1,'actual addressed planar face/floor')
 for q in PROOF['probes']:need(bool(s.isInside(V(*q['xyz']),1e-8))==q['material'],('independent source witness',q['xyz']))
 # Independent high-order quadrature of the chord integral, not from HLR or CAD construction.
 nodes,weights=np.polynomial.legendre.leggauss(80)
 def width(y,z):
  cx,cy,r=outer(z);return 2*math.sqrt(r*r-(y-cy)**2)
 def axial(y):
  val=0.
  for a,b in zip(STATIONS,STATIONS[1:]):
   z0,z1=a[0],b[0];val+=sum(w*width(y,(z0+z1)/2+(z1-z0)*t/2)for t,w in zip(nodes,weights))*(z1-z0)/2
  val-=12*(math.sqrt(256-y*y)-13)
  val-=6*2*math.sqrt(9-(y+2)**2)
  val-=4*2*math.sqrt(max(0,4-y*y))
  return val
 nominal=[axial(-2),axial(0),math.pi*outer(16)[2]**2,math.pi*outer(54.5)[2]**2]
 actual=[accurate_area(s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))))for p,n in [((0,-2,38),(0,1,0)),((0,0,38),(0,1,0)),((0,0,16),(0,0,1)),((0,0,54.5),(0,0,1))]]
 need(eq(actual,nominal,.002),'actual section areas independently integrated')
 gs=views(s);need(len(gs[4]['tangent_zero_area'])==1 and abs(gs[4]['material_section_area']-actual[0])<.002,'A tangent only zero area excluded from hatch contour, actual Boolean material area')
 return s,gs,{'faces':14,'actual_ruled_surfaces':surfaces,'actual_horizontal_station_circles':station_e,'actual_cylinders':cy,'analytic_volume_mm3':vol,'actual_volume_mm3':accurate_volume(s),'nonadaptive_default_volume_not_authoritative':s.Volume(),'numeric_loft_volume_bound_mm3':.0002,'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal,'section_integration_bound_mm2':.002,'A_tangent_zero_area':gs[4]['tangent_zero_area']}
F=lambda q:(115+2*q[0],260-2*q[1]);S1=lambda q:(250+2*q[0],260-2*q[1]);T=lambda q:(115+2*q[0],360-2*q[1]);D=lambda q:(115+2*q[0],60-2*q[1]);A=lambda q:(390+2*q[0],260-2*q[1]);B=lambda q:(520+2*q[0],260-2*q[1]);C=lambda q:(390+2*q[0],360-2*q[1]);E=lambda q:(520+2*q[0],360-2*q[1])
def check_pdf(path,s,gs):
 with fitz.open(str(path))as doc:
  need(len(doc)==1 and doc[0].rotation==0,'one actual A1 sheet');p=doc[0];verify_form1(p,page_format='А1',designation='СПУРВ.0396',name='Образец учебный с наклонными переходами шеек',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0396');z=Probe(p)
  for q,r,t,rot in[((43,108),(43,260),'76',True),((398,248),(398,260),'6',True)]:z.dim(q,r,t,rot)
  for q,r in[((89,108),(41,108)),((105,260),(41,260)),((404,248),(396,248)),((404,260),(396,260))]:need(z.exact(q,r,.30),'actual feature extensions')
  for q,out,xy in[((69,56),(-1,0),(59,42)),((161,56),(1,0),(174,42))]:z.cut(q,out,(0,1),'А',xy)
  for q,out,xy in[((69,360),(-1,0),(59,377)),((161,360),(1,0),(174,377))]:z.cut(q,out,(0,-1),'Б',xy)
  for yy,tag in[(228,'В'),(151,'Г')]:
   for q,out,xy in[((69,yy),(-1,0),(57,yy+18)),((161,yy),(1,0),(174,yy+18))]:z.cut(q,out,(0,1),tag,xy)
  for t,x,y in [('А-А',390,93),('Б-Б',520,93),('В-В',390,307),('Г-Г',520,307)]:z.tx(t,x,y)
  u=(math.sqrt(.5),-math.sqrt(.5))
  for c,r0,end,t in [(D((4,2)),6,190,'H: ⌀6'),(S1((0,34)),4,315,'K: ⌀4')]:
   q=pos(c,u,r0);el=pos(c,u,32);z.leader(q,el,(end,el[1]),t)
  # Addresses from actual independent cylinder centers, not a common fictitious axis.
  axis_strokes=0
  from centerlines import center_segments
  def axis(a,b,anchors,solid=False):
   nonlocal axis_strokes
   rows=center_segments(a,b,anchors=anchors,solid=solid)
   for q,r in rows:
    need(z.exact(q,r,.30),'actual addressed centreline segment width')
    for t in (.25,.5,.75):need(z.black(pos(q,(r[0]-q[0],r[1]-q[1]),t)),'actual physical centreline ink')
   axis_strokes+=len(rows)
   if not solid:need(len(rows)>1,'actual dash-dot axis pattern')
  for fn,ax in ((F,0),(S1,1)):
   for cx,cy,z0,z1 in [(4,-2,0,12),(0,0,20,50),(-3,4,59,76)]:
    u0=(cx,cy)[ax];a=fn((u0,z0));b=fn((u0,z1));axis((a[0],a[1]+3),(b[0],b[1]-3),[a,b])
  for fn,cx,cy,r0,small in [(D,4,2,9,False),(S1,0,34,2,True),(T,-3,4,10,False),(T,0,0,16,False),(D,0,0,16,False)]:
   c=fn((cx,cy));sz=2*r0+4;axis((c[0]-sz,c[1]),(c[0]+sz,c[1]),[c],small);axis((c[0],c[1]-sz),(c[0],c[1]+sz),[c],small)
  z.table((635,679,720,761,811),107,[('Z','Xц','Yц','⌀'),('0','4','-2','18'),('12','4','-2','18'),('20','0','0','32'),('50','0','0','32'),('59','-3','4','20'),('76','-3','4','20')])
  z.table((635,672,716,765,811),252,[('Эл.','X','Y','Z'),('H','4','-2','0–6'),('K','9–13','0','34'),('Пл.','13','—','28–40')])
  for tx,y in [('Координаты сечений, мм',97),('Z от нижней плоскости.',199),('X, Y от оси среднего цилиндра.',208),('X вправо, Y вверх на виде сверху.',217),('Координаты элементов, мм',242),('H — глухое осевое отверстие.',316),('K — глухое по X, глубина 4 мм.',325),('Пл. — открытая плоскость X13.',334)]:z.tx(tx,635,y,True)
  for tx,y in [('Разрезы Z16 и Z54,5 — В-В и Г-Г.',420),('Между табличными станциями Xц, Yц',430),('и ⌀ меняются линейно по Z.',439),('Образующие соединяют одинаковые',448),('азимуты соседних окружностей.',457)]:z.tx(tx,335,y,True)
  for i,t in enumerate(['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']):z.tx(t,652,479+9*i,True)
  counts=[];dense=0;h=[]
  for i,(g,fn)in enumerate(zip(gs,(F,S1,T,D,A,B,C,E))):
   rows=g['sharp']+g['silhouette']if i<4 else g['full']['sharp']+g['full']['silhouette']+g['section']
   c,d=z.contour(rows,fn);counts.append(c);dense+=d
  for g,fn,co,ai in[(gs[4],A,-2,1),(gs[5],B,0,1),(gs[6],C,16,2),(gs[7],E,54.5,2)]:
   full=g['full'];sd=segdata(segs(g['section']));fd=segdata(segs(g['section'])+segs(full['sharp']+full['silhouette']));rr=[]
   for a,b in segs(full['sharp']+full['silhouette']):
    for t in(.25,.5,.75):
     q=pos(a,(b[0]-a[0],b[1]-a[1]),t)
     if md(q,sd)>.4:rr.append(fn(q))
   need(all(z.black(q)for q in rr),'actual rear-only ink');cnt=[0,0];ink=[0,0]
   for x in np.arange(-18.3,18.3,.77):
    for y in np.arange(-18.3 if ai==2 else .3,18.3 if ai==2 else 76,.67):
     xx,yy=fn((x,y));yy=round((xx+yy)/4)*4-xx;y=(fn((0,0))[1]-yy)/2
     if md((x,y),fd)<.26 or ai==1 and not 0<y<76:continue
     j=int(s.isInside(V(x,co,y)if ai==1 else V(x,y,co),1e-8));cnt[j]+=1;ink[j]+=z.black((xx,yy),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch',co,cnt,ratio));h.append({'rear_only':len(rr),'sample_counts':cnt,'ratios':ratio})
  return {'true_HLR_segments':counts,'actual_contour_ink':dense,'actual_rear_and_hatch':h,'actual_mappings_2_to_1':8,'actual_cut_arrows':8,'actual_cut_open_stroke_mm':8,'actual_cut_outer_offset_mm':2.5,'actual_centerline_segments':axis_strokes,'axis_extension_paper_mm':3,'small_K_centerline_solid':True,'selected_glyph_1200dpi':z.checked,'aux':aux}
def mutation_witness(q,w,mode):
 pt=w['xyz'];got=bool(q.isInside(V(*pt),1e-8))
 if got==w['mutated']:return None
 # OCCT imported rational solid classifier can be ambiguous near ruled surface.
 # Do not silently drop. For this precise predeclared mirror station only, independently intersect
 # the actual CAD with its horizontal plane; actual face/curve distance rejects the false IN.
 x,y,z=pt;need(mode=='mirror_y_centers'and eq(pt,(8.585708654308739,-7.313771126337688,13.557284515116871),1e-10) and got and not w['mutated'],'unresolved actual source address disagreement')
 t=(z-12)/8;cx,cy,r=4*(1-t),2*(1-t),9+7*t;section=q.intersect(cq.Face.makePlane(200,200,V(0,0,z),V(0,0,1)));ed=section.Edges();need(len(section.Faces())==1 and len(ed)==1,'actual single section face')
 residual=max(abs(math.hypot(p.x-cx,p.y-cy)-r)for p in (ed[0].positionAt(j/360)for j in range(361)))
 dist=section.distance(cq.Vertex.makeVertex(*pt));analytic_dist=math.hypot(x-cx,y-cy)-r
 need(residual<1e-5 and abs(accurate_area(section)-math.pi*r*r)<.001 and dist>.01 and abs(dist-analytic_dist)<1e-5,'actual independent section face proves source outside despite classifier')
 return {'xyz':pt,'solid_classifier_IN':True,'actual_section_distance_mm':dist,'analytic_distance_mm':analytic_dist,'actual_section_max_radius_residual':residual,'actual_section_area_mm2':accurate_area(section),'decision':'section face OUT, solid classifier disagreement explicitly retained'}
def main():
 step=ROOT/'SPURV-0396.step';pdf=ROOT/'SPURV-0396.pdf';s,g,m=check_model(step);p=check_pdf(pdf,s,g);glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'actual glyph overlap');print('LIGHT PASS',m['actual_ruled_surfaces'],p,glyph,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('mirror_y_centers','shift_lower_bore','shift_side_bore_z','shift_seat_and_side_bore','wrong_upper_center','wrong_lower_transition_end','nonlinear_center_path','wrong_radii','wrong_station_z','wrong_side_bore_depth','through_instead_of_blind','wrong_flat_x','seat_omitted','wrong_lower_depth','missing_lower_hole','missing_side_hole'):
   f=td/'bad.step';make_model(f,mode)
   q=cq.importers.importStep(str(f)).val();need(q.isValid()and len(q.Solids())==1,'actual new valid mutant')
   if mode in PROOF['same_volume_mutations']:
    delta=accurate_volume(q)-accurate_volume(s);need(abs(delta)<.0002,'actual equal-volume numerical address trap')
    probes=PROOF['same_volume_mutations'][mode]['changed_address_probes']
    disagreements=[]
    for w in probes:
     result=mutation_witness(q,w,mode)
     if result:disagreements.append(result)
    same[mode]={'delta_mm3':delta,'actual_solid_classifier_changed_address_probes':len(probes)-len(disagreements),'actual_section_face_disagreements':disagreements,'source_changed_address_probes':len(probes)}
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in ('wrong_length','wrong_center','wrong_H_d','wrong_K_d','wrong_H_depth','wrong_K_depth','wrong_note','wrong_caption','wrong_station','reverse_А','reverse_Б','reverse_В','reverse_Г','bad_offset','short_stroke','solid_axis','wrong_axis_address','common_axis','wrong_small_center','wrong_scale_E','missing_rear_E','missing_hatch_A'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,g))
  for name,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(104,259,125,261)),('masked_cut',(67,54,71,58)),('masked_dimension',(41,180,45,190)),('masked_axis',(114,164,116,169)),('masked_table',(639,113,675,118))]:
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
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact PDF replay')
 report={'status':'pass','designation':'СПУРВ.0396','cad':m,'pdf':p,'glyph':glyph,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
