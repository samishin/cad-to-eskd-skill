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
def pz(x):return 12+4*((x-30)/15)**2
def qz(y):return 9-3*((y-55)/13)**2
def cinside(x,y):return (x-max(64,min(90,x)))**2+(y-14)**2<16
def expected(x,y,z):
 return 0<x<120 and 0<y<80 and 0<z<24 and not(15<x<45 and 12<y<32 and z>pz(x))and not(76<x<104 and 42<y<68 and z<qz(y))and not cinside(x,y)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':16,'CYLINDER':2,'EXTRUSION':2},'true ruled quadratic and analytic faces')
 vol=PROOF['predicted_material_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,24)),'actual bbox')
 curves=[]
 for k,axis,limits,ext,nom,fz,der in [('P',0,(15,45),(12,32),[(15,16),(30,8),(45,16)],pz,lambda x:8*(x-30)/225),('Q',1,(42,68),(76,104),[(42,6),(55,12),(68,6)],qz,lambda y:-6*(y-55)/169)]:
  fs=[f for f in s.Faces()if f.geomType()=='EXTRUSION'and ((f.BoundingBox().xmin<20)if k=='P'else(f.BoundingBox().xmin>70))]
  need(len(fs)==1,'one addressed exact ruled surface');f=fs[0];a=BRepAdaptor_Surface(f.wrapped);dir=a.Direction().Coord();need(abs(abs(dir[1-axis])-1)<1e-8,'true orthogonal extrusion axis')
  ed=[e for e in f.Edges()if e.geomType()=='BSPLINE'];need(len(ed)==2,'two exact quadratic boundary curves')
  bdat=[]
  for e in ed:
   b=BRepAdaptor_Curve(e.wrapped).BSpline();need(b.Degree()==2 and b.NbPoles()==3 and b.NbKnots()==2 and not b.IsRational() and eq([b.Knot(i)for i in(1,2)],(0,1))and [b.Multiplicity(i)for i in(1,2)]==[3,3] and all(abs(b.Weight(i)-1)<1e-8 for i in(1,2,3)),'actual degree2 exact nonrational polynomial knots and weights')
   pts=[b.Pole(i).Coord()for i in(1,2,3)];need(all(eq((q[axis],q[2]),p)for q,p in zip(pts,nom))and all(abs(q[1-axis]-pts[0][1-axis])<1e-8 for q in pts),'actual control poles, not stations')
   bdat.append(pts)
  need(eq(sorted(q[0][1-axis]for q in bdat),ext),'actual independent ruled extent')
  maxerr=0;maxnorm=0;count=0
  for u in np.linspace(a.FirstUParameter(),a.LastUParameter(),101):
   for v in np.linspace(a.FirstVParameter(),a.LastVParameter(),7):
    pt=a.Value(float(u),float(v)).Coord();err=abs(pt[2]-fz(pt[axis]));maxerr=max(maxerr,err)
    need(limits[0]-1e-8<=pt[axis]<=limits[1]+1e-8 and ext[0]-1e-8<=pt[1-axis]<=ext[1]+1e-8,'address extents')
    n0=np.array(f.normalAt(V(*pt)).toTuple());n=np.array([-der(pt[axis]),0,1]if axis==0 else[0,-der(pt[axis]),1]);n/=np.linalg.norm(n);maxnorm=max(maxnorm,abs(abs(np.dot(n,n0))-1));count+=1
  need(maxerr<1e-8 and maxnorm<1e-8,'actual surface stations/normal derivatives exact quadratic')
  # Explicitly prove middle pole is off the curve.
  need(abs(nom[1][1]-fz(nom[1][0]))>2,'control points distinct from actual centers')
  curves.append({'feature':k,'actual_degree':2,'actual_knots':[0,1],'multiplicities':[3,3],'rational':False,'actual_control_poles':bdat,'actual_extrusion_dir':dir,'actual_surface_samples':count,'max_station_error_mm':maxerr,'max_normal_dot_error':maxnorm,'actual_mid_station_z':fz(nom[1][0]),'actual_middle_pole_z':nom[1][1]})
  # independently inspect side walls and extent.
  sides=[]
  for w in s.Faces():
   if w.geomType()!='PLANE':continue
   b=w.BoundingBox();xs=(b.xmin,b.xmax);ys=(b.ymin,b.ymax);coords=[xs,ys]
   if (eq(coords[axis],limits)and any(eq(coords[1-axis],(z,z))for z in ext))or(eq(coords[1-axis],ext)and any(eq(coords[axis],(z,z))for z in limits)):
    if (k=='P' and b.zmax>23.999 and b.zmin>=11.999)or(k=='Q'and b.zmin<1e-8 and b.zmax<=9.001):sides.append(w)
  need(len(sides)==4,'four addressed vertical side walls of each curved cavity')
 cy=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  c=BRepAdaptor_Surface(f.wrapped).Cylinder();bb=f.BoundingBox();need(abs(c.Radius()-4)<1e-8 and abs(c.Location().Y()-14)<1e-8 and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((bb.zmin,bb.zmax),(0,24))and abs(f.Area()-96*math.pi)<1e-6,'true semicylinder address')
  rim=[BRepAdaptor_Curve(e.wrapped).Circle()for e in f.Edges()if e.geomType()=='CIRCLE'];need(len(rim)==2 and eq(sorted(q.Location().Z()for q in rim),(0,24)),'true analytic rims through')
  cy.append(c.Location().Coord())
 need(eq(sorted(c[0]for c in cy),(64,90)),'true capsule end centers')
 for yy in(10,18):
  fs=[f for f in s.Faces()if f.geomType()=='PLANE' and abs(f.Area()-624)<1e-6 and eq(f.Center().toTuple(),(77,yy,12))]
  need(len(fs)==1,'true tangent straight capsule walls')
  f=fs[0];need(sum(e.geomType()=='LINE' and abs(e.Length()-26)<1e-6 for e in f.Edges())==2,'true straight capsule edge length')
  for xx in(64,90):
   edge=[e for e in f.Edges()if e.geomType()=='LINE'and abs(e.Length()-24)<1e-6 and eq(e.Center().toTuple(),(xx,yy,12))]
   need(len(edge)==1 and any(g.geomType()=='CYLINDER'and any(e.isSame(edge[0])for e in g.Edges())and abs(abs(g.normalAt(V(xx,yy,12)).dot(f.normalAt()))-1)<1e-8 for g in s.Faces()),'actual shared tangent join')
 comp=cq.Solid.makeBox(120,80,24).cut(s).clean();solids=comp.Solids();need(comp.isValid() and len(solids)==3,'actual complement three independent connected voids')
 matches=[]
 for v,p in zip(PROOF['predicted_removed_volumes_mm3'],[(30,22,18),(90,55,5),(75,14,12)]):
  a=[q for q in solids if q.isInside(V(*p),1e-8)];need(len(a)==1 and abs(a[0].Volume()-v)<1e-5,'actual distinct void volume/address');matches.append(a[0])
 need(all(not a.isSame(b)for i,a in enumerate(matches)for b in matches[i+1:]),'actual independent complement voids')
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['xyz']))
 cnt=Counter()
 for x in np.arange(.23,120,4.7):
  for y in np.arange(.41,80,3.8):
   for z in(.3,2.7,5.3,8.4,11.3,12.7,15.4,17.4,21.4,23.3):
    p=x,y,z;need(s.isInside(V(*p),1e-8)==bool(expected(*p)),('actual nominal occupancy',p));cnt['material'if expected(*p)else'void']+=1
 actual=[]
 for p,n in[((60,22,10),(0,1,0)),((90,40,10),(1,0,0)),((60,14,10),(0,1,0))]:actual.append(sorted(f.Area()for f in s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))).Faces()))
 nominal=[120*24-30*(24-40/3),80*24-26*8-8*24,120*24-30*(24-40/3)-34*24]
 need(eq([sum(a)for a in actual],nominal,.0001),'actual exact section area each distinct station')
 return s,views(s),{'faces':20,'exact_quadratic_ruled_surfaces':curves,'actual_capsule_cylinder_centers':cy,'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_connected_void_components':[q.Volume()for q in matches],'actual_material_void_witnesses':dict(cnt),'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal,'section_integration_bound_mm2':.0001}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0378',name='Блок учебный с двумя криволинейными днищами',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0378')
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
  F=lambda q:(90+2*q[0],320-2*q[1]);T=lambda q:(90+2*q[0],545-2*q[1]);D=lambda q:(90+2*q[0],55-2*q[1]);A=lambda q:(410+2*q[0],143-2*q[1]);B=lambda q:(450+2*q[0],268-2*q[1]);VV=lambda q:(410+2*q[0],393-2*q[1]);fns=(F,T,D,A,B,VV)
  count=[];dense=0;curved_rows=[]
  def para(row,i):
   if len(row)<3 or i not in (3,4,5):return False
   lo,hi,f=(42,68,qz)if i==4 else(15,45,pz)
   return all(lo-1e-6<=a<=hi+1e-6 and abs(f(a)-b)<1e-5 for a,b in row)
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    iscurve=para(row,i)or (i in(1,2)and len(row)>20 and any(max(abs(math.hypot(a-x,b-(14 if i==1 else -14))-4)for a,b in row)<1e-5 for x in(64,90)))
    if iscurve:
     curved_rows.append((i,len(row)))
     for q in row:need(black(fn(q),1),'actual projected analytical curve raster')
     continue
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  # Physical quadratic Bézier curves: exact underlying polynomial, not control polygon or approximate HLR segmented ink.
  cubics=[]
  for i,fn,nom in[(3,A,[(15,16),(30,8),(45,16)]),(4,B,[(42,6),(55,12),(68,6)]),(5,VV,[(15,16),(30,8),(45,16)])]:
   a,b,c=nom;v=lambda a,b:tuple((a[i]+2*b[i])/3 for i in(0,1));target=[fn(a),fn(v(a,b)),fn(v(c,b)),fn(c)]
   def coords(it):return[tuple(k/U for k in q)for q in it[1:]]
   hits=[coords(it)for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.6)<.005 for it in d['items']if it[0]=='c'and (all(eq(q,r,.003)for q,r in zip(coords(it),target))or all(eq(q,r,.003)for q,r in zip(coords(it)[::-1],target)))]
   need(len(hits)==1,'actual single true cubic representation of quadratic floor, not control polygon')
   pp=np.asarray(hits[0]);err=0
   for t in np.linspace(0,1,201):
    q=(1-t)**3*pp[0]+3*(1-t)**2*t*pp[1]+3*(1-t)*t*t*pp[2]+t**3*pp[3];x=(q[0]-fn((0,0))[0])/2;z=(fn((0,0))[1]-q[1])/2
    er=abs(z-(qz(x)if i==4 else pz(x)));err=max(err,er);need(black(tuple(q),0),'actual quadratic curve ink')
   need(err<.0002,'actual quadratic PDF curve radial polynomial residual')
   cubics.append(err)
  # Four physical semicircles, each actual cubic arc pair; exact analytic circle radius and sides checked independently above.
  circles=[]
  for fn,n in((T,1),(D,-1)):
   for i,x in enumerate((64,90)):
    c=fn((x,14*n));r=8
    bb=(c[0]-r if i==0 else c[0],c[1]-r,c[0]if i==0 else c[0]+r,c[1]+r)
    ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),bb,.04)and len(d['items'])==2 and all(it[0]=='c'for it in d['items'])]
    need(len(ds)==1,'actual two cubic semicircle smooth arc, not polyline')
    err=0
    for it in ds[0]['items']:
     q=np.asarray([tuple(v/U for v in p)for p in it[1:]])
     for a in np.linspace(0,1,101):
      pt=(1-a)**3*q[0]+3*(1-a)**2*a*q[1]+3*(1-a)*a*a*q[2]+a**3*q[3];err=max(err,abs(math.dist(pt,c)-r))
    need(err<.004,'actual circle cubic approximation')
    for k in range(181):
     a=math.radians(k+(90 if i==0 else -90));need(black((c[0]+r*math.cos(a),c[1]+r*math.sin(a)),0),'actual capsule arc raster')
    circles.append(err)
  marks=[]
  for yy,lab in[(501,'А'),(517,'В')]:
   for q,out,xy in[((76,yy),(-1,0),(68,yy+11)),((344,yy),(1,0),(356,yy+11))]:
    marks.append((lab,xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0],q[1]+13),q,.30),'actual cut stroke8 and 2.5 offset');arr(q,(0,-1),True)
  for q,out,xy in[((270,41),(0,-1),(286,42)),((270,229),(0,1),(286,228))]:
   marks.append(('Б',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and offset2.5');arr(q,(-1,0),True)
  dims=[((90,257),(330,257),'120',False),((64,272),(64,320),'24',True),((48,385),(48,545),'80',True),((396,119),(396,143),'12',True),((632,250),(632,268),'9',True)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  for q,r in[((90,272),(90,255)),((330,272),(330,255)),((90,272),(62,272)),((90,320),(62,320)),((90,385),(46,385)),((90,545),(46,545)),((470,119),(394,119)),((410,143),(394,143)),((560,250),(634,250)),((610,268),(634,268))]:need(exact(q,r,.30),'actual exact extension address')
  c=T((90,14));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,8);el=plus(c,u,23);end=(315,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual R4 radial through true projected circle center');arr(q,(-u[0],-u[1]))
  from centerlines import check_cross,center_segments
  axes=0
  for fn,n in((T,1),(D,-1)):
   c1=fn((64,14*n));c2=fn((90,14*n))
   for a,b,anchors in[((c1[0]-14,c1[1]),(c2[0]+14,c2[1]),[c1,c2]),*(( (c[0],c[1]-13),(c[0],c[1]+13),[c])for c in(c1,c2))]:
    for k,l in center_segments(a,b,anchors=anchors):need(exact(k,l,.30),'actual capsule centerline');axes+=1
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx in[(0,A,gs[3],np.arange(.7,120,2.3)),(1,B,gs[4],np.arange(.7,80,2.3)),(2,VV,gs[5],np.arange(.7,120,2.3))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.7,24,.9):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<24 or md((x,z),fd)<.45:continue
     j=int(s.isInside(V(x,22 if i==0 else 14,z)if i!=1 else V(90,x,z),1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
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
  for t,x,y in [('А-А',530,82),('Б-Б',530,207),('В-В',530,332),('P',151,471),('Q',270,205),('2×R4',(el[0]+end[0])/2,el[1]-1.5)]:tx(t,x,y)
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*11),(cols[-1],y+i*11),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+11*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+11*i)
  table((670,736,781,826),54,[('Точка','X','Z'),('Кривая','15','16'),('Кривая','22,5','13'),('Кривая','30','12'),('Кривая','37,5','13'),('Кривая','45','16')])
  table((670,736,781,826),176,[('Точка','Y','Z'),('Кривая','42','6'),('Кривая','48,5','8,25'),('Кривая','55','9'),('Кривая','61,5','8,25'),('Кривая','68','6')])
  table((670,718,756,794,826),291,[('Центр','X','Y','Z'),('C1','64','14','0–24'),('C2','90','14','0–24')])
  for t,y in [('P: X15–45; Y12–32; Z24.',35),('Z=12+4((X-30)/15)²',45),('Полюса P (X; Z), не точки кривой:',130),('(15;16), (30;8), (45;16).',139),('Q: X76–104; Y42–68; Z0.',157),('Z=9-3((Y-55)/13)²',167),('Полюса Q (Y; Z), не точки кривой:',252),('(42;6), (55;12), (68;6).',261),('C: сквозной продолговатый паз.',282)]:tx(t,672,y,True)
  for i,t in enumerate(['1. P и Q — квадратичные линейчатые','   поверхности: P вдоль Y, Q вдоль X.','   P, Q и C не сообщаются.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']):tx(t,652,455+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_quadratic_cubic_station_residual_mm':cubics,'actual_covered_HLR_curve_rows':curved_rows,'actual_PDF_circle_cubic_max_error_mm':circles,'actual_circle_raster_witnesses':724,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0378.step';pdf=ROOT/'SPURV-0378.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('body_x','P_shift','reverse_P','P_flat','P_deep','P_through','P_facet','P_missing','Q_shift','Q_flat','Q_reverse','Q_shallow','Q_through','Q_facet','Q_missing','C_shift','C_r','C_blind','C_missing'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('P_shift','reverse_P','P_flat','Q_shift','Q_flat','Q_reverse','C_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','missing_hatch_A','missing_hatch_B','missing_hatch_V','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_X','wrong_Y','wrong_H','wrong_radius','wrong_P_station','wrong_Q_station','wrong_P_table','wrong_Q_table','solid_axis','polygon_floor_A','polygon_floor_B','polygon_floor_V','polygon_capsule','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,319,130,321)),('masked_curve',(468,118,472,120)),('masked_table',(744,87,747,90)),('masked_cut',(74,499,78,503))]:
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
 report={'status':'pass','designation':'СПУРВ.0378','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
