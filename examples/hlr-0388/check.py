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
def expected(x,y,z):
 return 0<z<40 and ((x-z/4)/30)**2+(y/18)**2<1 and (x-5)**2+(y-8)**2>16 and not(z>32 and (x-20)**2+(y+6)**2<9)and not(z<7 and ((x+10)/4)**2+((y+7)/2)**2<1)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':4,'CYLINDER':2,'EXTRUSION':2},'true planes analytic cylinders and extrusion')
 vol=PROOF['predicted_material_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-30,40,-18,18,0,40),1e-4),'actual bbox')
 surfaces=[]
 for key,a,b,lo,hi,center_fn,direction in[('outer',30,18,0,40,lambda z:(z/4,0),(1/math.sqrt(17),0,4/math.sqrt(17))),('B',4,2,0,7,lambda z:(-10,-7),(0,0,1))]:
  fs=[f for f in s.Faces()if f.geomType()=='EXTRUSION'and abs(BRepAdaptor_Surface(f.wrapped).BasisCurve().Ellipse().MajorRadius()-a)<1e-8];need(len(fs)==1,'unique actual elliptical extrusion')
  f=fs[0];ad=BRepAdaptor_Surface(f.wrapped);c=ad.BasisCurve().Ellipse()
  need(eq((c.MajorRadius(),c.MinorRadius()),(a,b))and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and abs(abs(np.dot(ad.Direction().Coord(),direction))-1)<1e-8,'true analytical ellipse and extrusion vector')
  need(abs(ad.LastUParameter()-ad.FirstUParameter()-2*math.pi)<1e-7 and abs(ad.LastVParameter()-ad.FirstVParameter()-(math.sqrt(1700)if key=='outer'else 7))<1e-7,'actual entire ruled extrusion extent')
  edges=[BRepAdaptor_Curve(e.wrapped).Ellipse()for e in f.Edges()if e.geomType()=='ELLIPSE'];need(len(edges)==2 and eq(sorted(e.Location().Z()for e in edges),(lo,hi)),'two true horizontal ellipses')
  for e in edges:
   z=e.Location().Z();need(eq(e.Location().Coord()[:2],center_fn(z))and eq((e.MajorRadius(),e.MinorRadius()),(a,b))and abs(abs(e.Axis().Direction().Z())-1)<1e-8 and abs(abs(e.XAxis().Direction().X())-1)<1e-8,'true end ellipse center and oriented semiaxes')
  err=0;ner=0;cnt=0
  for u in np.linspace(ad.FirstUParameter(),ad.LastUParameter(),121):
   for v in np.linspace(ad.FirstVParameter(),ad.LastVParameter(),5):
    x,y,z=ad.Value(float(u),float(v)).Coord();cx,cy=center_fn(z);er=abs(((x-cx)/a)**2+((y-cy)/b)**2-1);err=max(err,er)
    n0=np.array(f.normalAt(V(x,y,z)).toTuple());n=np.array([(x-cx)/a**2,(y-cy)/b**2,-.25*(x-cx)/a**2 if key=='outer'else 0]);n/=np.linalg.norm(n);ner=max(ner,abs(abs(np.dot(n,n0))-1));cnt+=1
  need(err<1e-8 and ner<1e-8,'actual multi-station ellipse invariant and ruled normal')
  surfaces.append({'feature':key,'semiaxes':(a,b),'actual_direction':ad.Direction().Coord(),'actual_end_centers':[e.Location().Coord()for e in edges],'actual_samples':cnt,'max_ellipse_equation_residual':err,'max_normal_dot_error':ner})
 # Independently intersect five true horizontal planes and prove constant actual outer ellipse, not bbox.
 sections_xy=[]
 for z in(0,10,20,30,40):
  # At end stations use actual end face; at intermediate use actual plane/body intersection.
  p=cq.Face.makePlane(200,200,V(0,0,z),V(0,0,1))
  section=s.intersect(p);ed=[BRepAdaptor_Curve(e.wrapped).Ellipse()for e in section.Edges()if e.geomType()=='ELLIPSE'and abs(BRepAdaptor_Curve(e.wrapped).Ellipse().MajorRadius()-30)<1e-8]
  if z in(0,40):
   need(len(ed)==1 and eq((ed[0].MajorRadius(),ed[0].MinorRadius()),(30,18))and eq(ed[0].Location().Coord(),(z/4,0,z)),'actual end ellipse invariant')
   sections_xy.append({'z':z,'center':ed[0].Location().Coord(),'semiaxes':(ed[0].MajorRadius(),ed[0].MinorRadius()),'actual_curve_type':'ELLIPSE'})
  else:
   # OCCT intersection represents the exact analytic surface crossing by a fitted BSPLINE. Verify physical points and bounds, never claim that output curve itself is analytic.
   bs=[e for e in section.Edges()if e.geomType()=='BSPLINE'];need(len(bs)==1,'one actual horizontal intersection curve')
   e=bs[0];b0=e.BoundingBox();pts=[e.positionAt(j/360).toTuple()for j in range(361)]
   er=max(abs(((x-z/4)/30)**2+(y/18)**2-1)for x,y,zz in pts)
   need(er<1e-7 and max(abs(zz-z)for x,y,zz in pts)<1e-8 and eq((b0.xmin,b0.xmax,b0.ymin,b0.ymax),(z/4-30,z/4+30,-18,18),1e-5),'actual intermediate BRep fitted curve matches analytic invariant')
   sections_xy.append({'z':z,'actual_curve_type':'BSPLINE_intersection_approximation','actual_bounds':(b0.xmin,b0.xmax,b0.ymin,b0.ymax),'actual_samples':361,'max_ellipse_equation_residual':er})
 cy=[]
 for key,r,x,y,lo,hi in [('T',4,5,8,0,40),('A',3,20,-6,32,40)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'unique actual vertical cylinder')
  f=fs[0];ad=BRepAdaptor_Surface(f.wrapped);c=ad.Cylinder();b=f.BoundingBox();need(eq(c.Location().Coord()[:2],(x,y))and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((b.zmin,b.zmax),(lo,hi))and abs(f.Area()-2*math.pi*r*(hi-lo))<1e-5,'actual cylinder addressed axis, radius and finite extent')
  cy.append({'feature':key,'center':c.Location().Coord(),'axis':c.Axis().Direction().Coord(),'radius':r,'z':[lo,hi]})
 for p0,ar,n in[((20,-6,32),9*math.pi,(0,0,1)),((-10,-7,7),8*math.pi,(0,0,-1))]:
  need(sum(f.geomType()=='PLANE' and eq(f.Center().toTuple(),p0)and abs(f.Area()-ar)<1e-5 and eq(f.normalAt().toTuple(),n)for f in s.Faces())==1,'actual distinct flat floor')
 # Independent ruled loft of two true ellipses, no call to generator extrusion implementation.
 wires=[cq.Wire.makeEllipse(30,18,V(z/4,0,z),V(0,0,1),V(1,0,0))for z in(0,40)]
 envelope=cq.Solid.makeLoft(wires,ruled=True);need(envelope.isValid()and abs(envelope.Volume()-30*18*40*math.pi)<.0002,'independent ruled loft numerical envelope volume')
 comp=envelope.cut(s).clean();sol=comp.Solids();need(comp.isValid()and len(sol)==3,'actual complement independent three voids')
 expected_vol=[16*math.pi*40,9*math.pi*8,8*math.pi*7];actual_void=[]
 for pt,v in zip([(5,8,20),(20,-6,36),(-10,-7,3)],expected_vol):
  hits=[g for g in sol if g.isInside(V(*pt),1e-8)];need(len(hits)==1 and abs(hits[0].Volume()-v)<1e-5,'actual independent addressed void volume');actual_void.append(hits[0].Volume())
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['xyz']))
 cnt=Counter()
 for x in np.arange(-29.73,40,3.7):
  for y in np.arange(-17.41,18,2.8):
   for z in(.3,2.7,5.3,8.4,11.3,12.7,15.4,17.4,21.4,25.3,29.3,33.3,37.3,39.3):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 width=lambda y:60*math.sqrt(1-(y/18)**2)
 F=lambda t:(t*math.sqrt(1-t*t)+math.asin(t))/2
 nominal=[40*width(8)-8*40,40*width(-6)-6*8-2*math.sqrt(12)*7,40*width(-7)-8*7-2*math.sqrt(8)*8,36*120*(F(-1/3)-F(-2/3))-4*7]
 actual=[]
 for p,n0 in[((0,8,20),(0,1,0)),((0,-6,20),(0,1,0)),((0,-7,20),(0,1,0)),((-10,0,20),(1,0,0))]:actual.append(sorted(f.Area()for f in s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n0))).Faces()))
 need(eq([sum(a)for a in actual],nominal,.002),'actual independent section area each addressed station')
 return s,views(s),{'faces':8,'actual_elliptical_surfaces':surfaces,'actual_horizontal_station_ellipses':sections_xy,'actual_cylinders':cy,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_independent_void_volumes_mm3':actual_void,'independent_loft_envelope_volume_mm3':envelope.Volume(),'independent_loft_volume_bound_mm3':.0002,'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal,'section_integration_bound_mm2':.002}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0388',name='Образец учебный с наклонными образующими эллиптической призмы',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0388')
  # This flat black drawing profile does not permit opaque nonblack overpaint (including local white masks).
  paths=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.)) and (r.get('color') is None or r.get('color')==(0.,0.,0.)) for r in paths),'unsupported overpaint / masked physical ink')
  bins={};arrows=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03) and eq(r,b,.03) for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=1):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return (q[0]+t*d[0],q[1]+t*d[1])
  def unit(v):l=math.hypot(*v);return(v[0]/l,v[1]/l)
  def arr(q,d,big=False):
   d=unit(d);h=5.5 if big else 2.7;b=plus(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
   need(any(all(any(eq(a,v,.045)for v in row)for a in (q,plus(b,n,w),plus(b,n,-w)))for row in arrows),'physical directed arrow actual fill');need(black(plus(q,d,-.7)),'actual arrow ink')
  F=lambda q:(170+2*q[0],245-2*q[1]);T=lambda q:(170+2*q[0],345-2*q[1]);D=lambda q:(170+2*q[0],75-2*q[1]);A=lambda q:(400+2*q[0],130-2*q[1]);B=lambda q:(650+2*q[0],130-2*q[1]);VV=lambda q:(400+2*q[0],300-2*q[1]);G=lambda q:(650+2*q[0],300-2*q[1]);fns=(F,T,D,A,B,VV,G)
  count=[];dense=0;curved_rows=[];collapsed=0
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    iscurve=(i in(1,2)and len(row)>20 and any(max(abs(((a-x)/r0)**2+((b-y)/r1)**2-1)for a,b in row)<1e-5 for x,y,r0,r1 in [(0,0,30,18),(10,0,30,18),(5,8 if i==1 else -8,4,4),(20,-6,3,3),(-10,7,4,2)]))
    if iscurve:
     curved_rows.append((i,len(row)))
     for q in row:need(black(fn(q),1),'actual projected analytical curve raster')
     continue
    pp=np.asarray(row);v=pp[-1]-pp[0];ll=np.linalg.norm(v)
    if len(row)>2 and ll>1e-6 and np.max(np.abs(v[0]*(pp[:,1]-pp[0,1])-v[1]*(pp[:,0]-pp[0,0])))/ll<1e-7 and np.min((pp-pp[0])@v/ll**2)>=-1e-8 and np.max((pp-pp[0])@v/ll**2)<=1+1e-8:
     row=[row[0],row[-1]];collapsed+=1
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  curves=[]
  for fn,ell in[(T,[(10,0,30,18,0,360),(0,0,30,18,90,180),(5,8,4,4,0,360),(20,-6,3,3,0,360)]),(D,[(0,0,30,18,0,360),(10,0,30,18,-90,180),(5,-8,4,4,0,360),(-10,7,4,2,0,360)])]:
   for x,y,a0,b0,start,sweep in ell:
    c=fn((x,y));a=2*a0;b=2*b0
    bb=(c[0]-a,c[1]-b,c[0]+a,c[1]+b)if sweep==360 else(c[0]-a,c[1]-b,c[0],c[1]+b)if start==90 else(c[0],c[1]-b,c[0]+a,c[1]+b)
    ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),bb,.04)and len(d['items'])==sweep//90 and all(it[0]=='c'for it in d['items'])]
    need(len(ds)==1,'actual smooth native ellipse/circle, not polygon')
    err=0
    for it in ds[0]['items']:
     q=np.asarray([tuple(v/U for v in p)for p in it[1:]])
     for t in np.linspace(0,1,101):
      pt=(1-t)**3*q[0]+3*(1-t)**2*t*q[1]+3*(1-t)*t*t*q[2]+t**3*q[3];err=max(err,abs(((pt[0]-c[0])/a)**2+((pt[1]-c[1])/b)**2-1))
    need(err<.00065,'actual measured native PDF cubic ellipse equation approximation')
    for k in range(sweep+1):
     t=math.radians(start+k);q=(c[0]+a*math.cos(t),c[1]-b*math.sin(t));need(black(q,1 if k in(0,sweep)else 0),'actual analytic ellipse projected raster')
    curves.append({'semiaxes':(a0,b0),'normalized_equation_error':err,'stations':sweep+1})
  need(len(curved_rows)==13,'exactly thirteen analytically projected curved HLR rows')
  marks=[]
  for yy,lab,dd in[(329,'А',(0,-1)),(357,'Б',(0,-1))]:
   for q,out,xy in[((96,yy),(-1,0),(82,yy+18)),((264,yy),(1,0),(279,yy+18))]:
    marks.append((lab,xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact(plus(q,dd,-13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,dd,True)
  for q,out,xy in[((96,61),(-1,0),(82,45)),((264,61),(1,0),(279,45))]:
   marks.append(('В',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0],q[1]-13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,(0,1),True)
  for q,out,xy in[((150,25),(0,-1),(166,20)),((150,125),(0,1),(166,133))]:
   marks.append(('Г',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and offset2.5');arr(q,(-1,0),True)
  dims=[((110,145),(130,145),'10',False),((82,165),(82,245),'40',True),((130,406),(250,406),'60',False),((270,309),(270,381),'36',True),((750,50),(750,66),'8',True),((480,286),(480,300),'7',True),((372,318),(388,318),'8',False)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in[((110,245),(110,143)),((130,165),(130,143)),((130,165),(80,165)),((110,245),(80,245)),((130,345),(130,408)),((250,345),(250,408)),((190,309),(272,309)),((190,381),(272,381)),((696,50),(752,50)),((696,66),(752,66)),((388,286),(482,286)),((455.2770798393,300),(482,300)),((372,300),(372,320)),((388,300),(388,320)),((632,300),(632,320)),((640,300),(640,320))]:need(exact(q,r,.30),'actual exact extension address')
  need(exact((627,318),(645,318),.30),'actual short dimension span extension');arr((632,318),(1,0));arr((640,318),(-1,0))
  lead=[]
  for c,u,r,R2,endx,t in[(T((5,8)),(math.sqrt(.5),-math.sqrt(.5)),8,43,260,'T: ⌀8'),(T((20,-6)),(math.sqrt(.5),math.sqrt(.5)),6,45,285,'A: ⌀6')]:
   q=plus(c,u,r);el=plus(c,u,R2);end=(endx,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual radial leader true addressed center');arr(q,(q[0]-el[0],q[1]-el[1]));lead.append((t,(el[0]+end[0])/2,el[1]-1.5))
  from centerlines import center_segments
  axes=0
  for a,b,anchors in[((168,253),(192,157),[F((0,0)),F((10,40))])]:
   for q,r in center_segments(a,b,anchors=anchors):need(exact(q,r,.30),'actual oblique geometric centerline');axes+=1
  for fn in(T,D):
   c0=fn((0,0));c1=fn((10,0))
   for a,b,anchors in[((c0[0]-67,c0[1]),(c1[0]+67,c1[1]),[c0,c1]),*(( (c[0],c[1]-43),(c[0],c[1]+43),[c])for c in(c0,c1))]:
    for q,r in center_segments(a,b,anchors=anchors):need(exact(q,r,.30),'actual translated ellipse centerline');axes+=1
  for fn,xy,a0,b0 in[(T,(5,8),4,4),(T,(20,-6),3,3),(D,(5,-8),4,4),(D,(-10,7),4,2)]:
   c=fn(xy);sx=2*a0+5;sy=2*b0+5
   for a,b in[((c[0]-sx,c[1]),(c[0]+sx,c[1])),((c[0],c[1]-sy),(c[0],c[1]+sy))]:
    for q,r0 in center_segments(a,b,anchors=[c]):need(exact(q,r0,.30),'actual addressed circular/elliptic centerline');axes+=1
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],np.arange(-29.3,40,1.3)),(1,B,gs[4],np.arange(-29.3,40,1.3)),(2,VV,gs[5],np.arange(-29.3,40,1.3)),(3,G,gs[6],np.arange(-17.3,18,1.3))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,40,.6):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<40 or md((x,z),fd)<.45:continue
     pt=[(x,8,z),(x,-6,z),(x,-7,z),(-10,x,z)][i]
     j=int(s.isInside(V(*pt),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace();checked=0
  def tx(t,x,y,base=False,rot=False):
   nonlocal checked
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and (rot and r['dir'][1]<-.99 and abs((r['bbox'][1]+r['bbox'][3])/2/U-y)<1.5 and abs(r['chars'][0][2][0]/U-x)<1.5 or not rot and abs((r['chars'][0][2][0]if base else (r['bbox'][0]+r['bbox'][2])/2)/U-x)<1 and abs(r['chars'][0][2][1]/U-y)<.15)];need(len(hs)==1,('addressed text',t,x,y))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    px=p.get_pixmap(dpi=1200,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);need(sum(v<140 for v in px.samples)>3,'selected 1200dpi individual glyph ink');checked+=1
  for q,r,t,rot in dims:
   if rot:tx(t,q[0]-1.8,(q[1]+r[1])/2,rot=True)
   else:tx(t,(q[0]+r[0])/2,q[1]-1.6)
  for t,x,y in [('А-А',410,35),('Б-Б',660,35),('В-В',410,205),('Г-Г',650,205),('B',144,51),('4',636,316),*lead]:tx(t,x,y)
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*11),(cols[-1],y+i*11),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+11*i)
  table((360,406,451,496,550),369,[('Эл.','X','Y','Z'),('T','5','8','0–40'),('A','20','-6','32–40'),('B','-10','-7','0–7')])
  for t,y in [('Координаты центров, мм',360),('Начало — центр нижнего эллипса.',425),('X вправо, Y вверх на виде сверху.',434),('Z от нижней плоскости, мм.',443),('T — вертикальное сквозное.',461),('A — верхнее глухое круглое.',470),('B — нижнее глухое эллиптическое.',479)]:tx(t,360,y,True)
  for i,t in enumerate(['1. Горизонтальные сечения —','   эллипсы 60×36; центры (Z/4; 0).','   Образующие параллельны вектору','   (10; 0; 40), мм.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']):tx(t,652,433+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_collinear_HLR_rows_combined':collapsed,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':7,'actual_covered_HLR_curve_rows':curved_rows,'actual_PDF_curve_approximation':curves,'actual_circle_arc_raster_witnesses':sum(q['stations']for q in curves),'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':8,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims)+1,'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0388.step';pdf=ROOT/'SPURV-0388.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('outer_a','outer_b','vertical_outer','shift_outer','skew_y','height','T_missing','T_r','T_blind','T_shift','A_missing','A_r','A_through','A_depth','A_shift','B_missing','B_axis','B_shift','B_through','B_depth','B_rotate','mirror_all'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('T_shift','A_shift','B_shift','B_rotate','mirror_all'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','missing_rear_G','missing_hatch_A','missing_hatch_B','missing_hatch_V','missing_hatch_G','reverse_А','reverse_Б','reverse_В','reverse_Г','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_shift','wrong_H','wrong_major','wrong_minor','wrong_T_d','wrong_A_d','wrong_A_depth','wrong_B_depth','wrong_B_major','wrong_B_minor','wrong_T_addr','wrong_B_addr','solid_axis','polygon_plan','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(120,244,140,246)),('masked_ellipse',(188,308,192,310)),('masked_table',(444,380,449,382)),('masked_cut',(94,327,98,331))]:
   f=td/'bad.pdf'
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(v*U for v in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual masked ink');doc.save(f)
   reject(mode,lambda:check_pdf(f,s,gs))
  for mode in('material_invent','tolerance_invent','roughness_invent','process_invent','release_true'):
   raw=json.loads((ROOT/'requirements.json').read_text())
   if mode=='material_invent':raw['unknown_fields']['material']='steel'
   if mode=='tolerance_invent':raw['unknown_fields']['general_tolerances']=.1
   if mode=='roughness_invent':raw['unknown_fields']['surface_roughness']=3.2
   if mode=='process_invent':raw['unknown_fields']['manufacturing_process']='invented'
   if mode=='release_true':raw['manufacturing_release_allowed']=True
   f=td/'bad.json';f.write_text(json.dumps(raw));out=td/'blocked.pdf';reject(mode,lambda:render(step,out,authority_path=f));need(not out.exists(),'unknown authority no PDF')
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0388','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
