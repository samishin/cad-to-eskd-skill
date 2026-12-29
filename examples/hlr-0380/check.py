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
def radius(z):
 if 18<z<42:return 19+5*((z-30)/12)**2
 if 54<z<78:return 27-3*((z-66)/12)**2
 return 24.
def expected(x,y,z):
 return 0<z<96 and x*x+y*y<radius(z)**2 and not(z<14 and (x-6)**2+(y+5)**2<16)and not(z>82 and (x+7)**2+(y-4)**2<25)and not(44<z<52 and x>20)
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid()and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':7,'CYLINDER':5,'REVOLUTION':2},'true exact revolved quadratic surface and analytic cylinders')
 vol=PROOF['predicted_material_volume_mm3'];need(abs(s.Volume()-vol)<1e-5,'independent exact nominal volume');bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-27,27,-27,27,0,96),1e-4),'actual bbox')
 curves=[]
 for k,lo,hi,nom,der in [('P',18,42,[(18,24),(30,14),(42,24)],lambda z:10*(z-30)/144),('Q',54,78,[(54,24),(66,30),(78,24)],lambda z:-6*(z-66)/144)]:
  fs=[f for f in s.Faces()if f.geomType()=='REVOLUTION'and abs(f.BoundingBox().zmin-lo)<1e-5];need(len(fs)==1,'one addressed exact revolved surface');f=fs[0];a=BRepAdaptor_Surface(f.wrapped)
  need(eq(a.AxeOfRevolution().Direction().Coord(),(0,0,1))and eq(a.AxeOfRevolution().Location().Coord()[:2],(0,0)),'actual revolution axis')
  b=a.BasisCurve().BSpline();need(b.Degree()==2 and b.NbPoles()==3 and b.NbKnots()==2 and not b.IsRational() and eq([b.Knot(i)for i in(1,2)],(0,1))and [b.Multiplicity(i)for i in(1,2)]==[3,3] and all(abs(b.Weight(i)-1)<1e-8 for i in(1,2,3)),'actual degree2 exact nonrational polynomial knots and weights')
  poles=[b.Pole(i).Coord()for i in(1,2,3)];need(all(eq((q[2],math.hypot(q[0],q[1])),p)for q,p in zip(poles,nom))and all(abs(q[1])<1e-8 for q in poles),'actual control poles, not stations')
  need(eq((a.FirstUParameter(),a.LastUParameter(),a.FirstVParameter(),a.LastVParameter()),(0,2*math.pi,0,1)),'actual entire revolution and curve interval')
  maxerr=0;maxnorm=0;count=0
  for u in np.linspace(a.FirstUParameter(),a.LastUParameter(),13):
   for v in np.linspace(a.FirstVParameter(),a.LastVParameter(),101):
    x,y,z=a.Value(float(u),float(v)).Coord();rr=math.hypot(x,y);err=abs(rr-radius(z));maxerr=max(maxerr,err)
    need(lo-1e-8<=z<=hi+1e-8,'actual axial address extents')
    n0=np.array(f.normalAt(V(x,y,z)).toTuple());n=np.array([x/rr,y/rr,-der(z)]);n/=np.linalg.norm(n);maxnorm=max(maxnorm,abs(abs(np.dot(n,n0))-1));count+=1
  need(maxerr<1e-8 and maxnorm<1e-8,'actual radial stations/normal derivatives exact quadratic')
  joins=[]
  for z in(lo,hi):
   es=[e for e in f.Edges()if e.geomType()=='CIRCLE'and abs(e.Center().z-z)<1e-7];need(len(es)==1,'actual transition ring')
   e=es[0];need(sum(g.geomType()=='CYLINDER' and any(e.isSame(h)for h in g.Edges())for g in s.Faces())==1,'actual transition shared with cylinder')
   n0=f.normalAt(V(24,0,z)).toTuple();dot=abs(n0[0]);need(abs(dot-1/math.sqrt(1+der(z)**2))<1e-8 and dot<.95,'actual intentional slope discontinuity not fillet');joins.append({'z':z,'slope':der(z),'normal_dot':dot})
  need(abs(nom[1][1]-radius(nom[1][0]))>2,'control points distinct from actual centers')
  curves.append({'feature':k,'actual_degree':2,'actual_knots':[0,1],'multiplicities':[3,3],'rational':False,'actual_control_poles':poles,'actual_surface_samples':count,'max_station_error_mm':maxerr,'max_normal_dot_error':maxnorm,'actual_mid_station_r':radius(nom[1][0]),'actual_middle_pole_r':nom[1][1],'actual_transition_joins':joins})
 bores=[]
 for key,x,y,r,z0,z1,floor in [('L',6,-5,4,0,14,14),('R',-7,4,5,82,96,82)]:
  fs=[f for f in s.Faces()if f.geomType()=='CYLINDER'and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()-r)<1e-8];need(len(fs)==1,'distinct eccentric bore actual cylinder');f=fs[0];c=BRepAdaptor_Surface(f.wrapped).Cylinder();bb=f.BoundingBox()
  need(eq(c.Location().Coord()[:2],(x,y)) and abs(abs(c.Axis().Direction().Z())-1)<1e-8 and eq((bb.zmin,bb.zmax),(z0,z1))and abs(f.Area()-2*math.pi*r*14)<1e-5,'true bore center radius/axis/length')
  floorfaces=[g for g in s.Faces()if g.geomType()=='PLANE'and eq(g.Center().toTuple(),(x,y,floor))and abs(g.Area()-math.pi*r*r)<1e-5 and abs(abs(g.normalAt().z)-1)<1e-8];need(len(floorfaces)==1,'actual flat bore floor')
  bores.append({'feature':key,'center':(x,y),'radius':r,'z':(z0,z1),'floor':floor})
 chord=2*math.sqrt(176);seg=576*math.acos(20/24)-20*math.sqrt(176)
 flat=[f for f in s.Faces()if f.geomType()=='PLANE'and eq(f.Center().toTuple(),(20,0,48))and abs(f.Area()-chord*8)<1e-5 and eq(f.normalAt().toTuple(),(1,0,0))]
 need(len(flat)==1,'true indexed bounded flat and normal');f=flat[0];bb=f.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(20,20,-chord/2,chord/2,44,52)),'true chord endpoints and axial address')
 for zz in(44,52):
  need(sum(g.geomType()=='PLANE' and abs(g.Center().z-zz)<1e-8 and abs(g.Area()-seg)<1e-5 for g in s.Faces())==1,'actual separate finite flat end planes')
 # Independent envelope constructed by revolution of mathematical source curve as an independent quadratic interpolation.
 # Use exact OCC three-point quadratic with poles checked directly above; verify all three removed regions by actual local intersection rather than same generator.
 for x,y,z,r in [(6,-5,0,4),(-7,4,82,5)]:
  q=cq.Solid.makeCylinder(r,14,V(x,y,z));need(s.intersect(q).Volume()<1e-7,'actual entire addressed cylindrical void')
 # Exact volume of cap from independent right-cylinder minus intersecting halfspace.
 cylinder=cq.Solid.makeCylinder(24,8,V(0,0,44));cap=cylinder.intersect(cq.Solid.makeBox(20,80,8,V(20,-40,44)));need(abs(cap.Volume()-seg*8)<1e-6 and cap.intersect(s).Volume()<1e-7,'actual indexed cap absent')
 for q in PROOF['probes']:need(s.isInside(V(*q['xyz']),1e-8)==q['material'],('independent source witness',q['xyz']))
 cnt=Counter();fallback=[]
 for x in np.arange(-26.73,27,3.8):
  for y in np.arange(-26.41,27,3.7):
   for z in(1.3,7.7,13.3,17.4,22.3,30.7,37.4,45.4,48.7,51.3,57.3,66.4,74.3,82.7,90.4,95.3):
    p=x,y,z;want=bool(expected(*p));got=s.isInside(V(*p),1e-8)
    if got!=want:
     # OCCT classifier occasional disagreement for imported revolved faces: an independent tiny Boolean box is decisive, never silently skip.
     dist=min(g.distance(cq.Vertex.makeVertex(*p))for g in s.Faces());need(dist>.02,('ambiguous grid witness',p,dist))
     b0=cq.Solid.makeBox(.02,.02,.02,V(*(a-.01 for a in p)));ratio=s.intersect(b0).Volume()/b0.Volume()
     need(abs(ratio-(1 if want else 0))<1e-5,('independent actual BRep Boolean witness',p,ratio,want));fallback.append({'xyz':p,'classifier':got,'Boolean_volume_ratio':ratio,'distance_to_actual_face_mm':dist})
    cnt['material'if want else'void']+=1
 actual=[];normals=[(5/math.sqrt(61),6/math.sqrt(61),0),(4/math.sqrt(65),7/math.sqrt(65),0),(0,0,1)]
 for p,n in[((0,0,48),normals[0]),((0,0,48),normals[1]),((0,0,48),normals[2])]:actual.append(sorted(f.Area()for f in s.intersect(cq.Face.makePlane(400,400,V(*p),V(*n))).Faces()))
 nominal=[4544-14*(8+2*math.sqrt(25-121/61)),4544-14*(10+2*math.sqrt(16-121/65))-8*(24-20*math.sqrt(65)/7),576*math.pi-seg]
 need(eq([sum(a)for a in actual],nominal,.002),'actual section areas at true addressed oblique planes and transverse plane')
 return s,views(s),{'faces':14,'exact_quadratic_revolved_surfaces':curves,'actual_bores':bores,'actual_flat':{'normal':f.normalAt().toTuple(),'chord_mm':chord,'z':[44,52],'actual_area_mm2':f.Area(),'removed_cap_volume_mm3':cap.Volume()},'analytic_volume_mm3':vol,'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(cnt),'OCC_classifier_disagreements_resolved_by_actual_boolean':fallback,'source_probes':len(PROOF['probes']),'actual_BRep_section_areas_mm2':actual,'analytic_section_areas_mm2':nominal,'section_integration_bound_mm2':.002,'actual_oblique_cut_normals':normals}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0380',name='Образец учебный с двумя криволинейными поясами',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0380')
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
  F=lambda q:(320+2*q[0],130-2*q[1]);T=lambda q:(170+2*q[0],130-2*q[1]);D=lambda q:(660+2*q[0],130-2*q[1]);A=lambda q:(120+2*q[0],300-2*q[1]);B=lambda q:(425+2*q[0],300-2*q[1]);VV=lambda q:(180+2*q[0],477-2*q[1]);fns=(F,T,D,A,B,VV)
  count=[];dense=0;curved_rows=[]
  def para(row,i):
   if len(row)<3 or i not in (0,3,4):return False
   return any(all(lo-1e-6<=a<=hi+1e-6 and abs(sg*radius(a)-b)<1e-5 for a,b in row)for lo,hi in((18,42),(54,78))for sg in(-1,1))
  for i,(fn,g)in enumerate(zip(fns,gs)):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    iscurve=para(row,i)or (i in(1,2)and len(row)>20 and any(max(abs(math.hypot(a-x,b-y)-r)for a,b in row)<.005 for x,y,r in [(0,0,24),(0,0,27),((-4 if i==1 else -5),(-7 if i==1 else 6),(5 if i==1 else 4))]))
    if iscurve:
     curved_rows.append((i,len(row)))
     for q in row:need(black(fn(q),1),'actual projected analytical curve raster')
     continue
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),1 if math.dist(q,r)<.08 else 0),('actual black contour raster',i,q,r,j,n));dense+=1
   count.append(n0)
  # Physical quadratic paths exactly derived from actual BRep, independently verify against mathematical nominal.
  cubics=[]
  for i,fn in[(0,F),(3,A),(4,B)]:
   for lo,mid,hi,rm in[(18,30,42,14),(54,66,78,30)]:
    for sg in(-1,1):
     a,b,c=(lo,24*sg),(mid,rm*sg),(hi,24*sg);v=lambda a,b:tuple((a[i]+2*b[i])/3 for i in(0,1));target=[fn(a),fn(v(a,b)),fn(v(c,b)),fn(c)]
     def coords(it):return[tuple(k/U for k in q)for q in it[1:]]
     hits=[coords(it)for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.6)<.005 for it in d['items']if it[0]=='c'and (all(eq(q,r,.003)for q,r in zip(coords(it),target))or all(eq(q,r,.003)for q,r in zip(coords(it)[::-1],target)))]
     need(len(hits)==1,'actual single true cubic representation of quadratic meridian, not control polygon')
     pp=np.asarray(hits[0]);err=0
     for t in np.linspace(0,1,201):
      q=(1-t)**3*pp[0]+3*(1-t)**2*t*pp[1]+3*(1-t)*t*t*pp[2]+t**3*pp[3];z=(q[0]-fn((0,0))[0])/2;r=(fn((0,0))[1]-q[1])/2
      er=abs(r-sg*radius(z));err=max(err,er);need(black(tuple(q),1 if t in (0.,1.) else 0),('actual meridian curve ink',i,lo,sg,t,q.tolist(),err))
     need(err<.0003,'actual quadratic PDF curve polynomial residual')
     cubics.append(err)
  circles=[]
  for fn,pc in((T,(-4,-7,5)),(D,(-5,6,4))):
   for x,y,r0 in[(0,0,24),(0,0,27),pc]:
    c=fn((x,y));r=2*r0
    bb=(c[0]-r,c[1]-r,c[0]+r,c[1]+r)
    ds=[d for d in paths if d['type']=='s'and abs((d.get('width')or 0)/U-.60)<.005 and eq(tuple(v/U for v in d['rect']),bb,.04)and len(d['items'])==4 and all(it[0]=='c'for it in d['items'])]
    need(len(ds)==1,'actual smooth circle, not polyline')
    err=0
    for it in ds[0]['items']:
     q=np.asarray([tuple(v/U for v in p)for p in it[1:]])
     for a in np.linspace(0,1,101):
      pt=(1-a)**3*q[0]+3*(1-a)**2*a*q[1]+3*(1-a)*a*a*q[2]+a**3*q[3];err=max(err,abs(math.dist(pt,c)-r))
    need(err<.016,'actual measured native PDF cubic radius approximation')
    for k in range(360):a=math.radians(k);need(black((c[0]+r*math.cos(a),c[1]+r*math.sin(a)),0),'actual circle raster')
    circles.append(err)
  marks=[]
  for c,axis,d,lab in[(D((0,0)),unit((-5,-6)),unit((-6,5)),'А'),(T((0,0)),unit((-4,7)),unit((7,4)),'Б')]:
   # projection from original independent normal: d orthogonal to trace axis, toward observer's negative normal.
   need(abs(np.dot(axis,d))<1e-10,'orthogonal actual section direction')
   for sg in(-1,1):
    out=(axis[0]*sg,axis[1]*sg);q=plus(c,out,67);xy=plus(plus(q,out,8),d,-12);marks.append((lab,xy))
    need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact(plus(q,d,-13),q,.30),'oblique actual cut stroke8 and offset2.5');arr(q,d,True)
  for q,out,xy in[((416,62),(0,-1),(432,62)),((416,198),(0,1),(432,198))]:
   marks.append(('В',xy));need(exact(plus(q,out,2.5),plus(q,out,-5.5),.8)and exact((q[0]+13,q[1]),q,.30),'actual cut stroke8 and offset2.5');arr(q,(-1,0),True)
  dims=[((320,44),(512,44),'96',False),((540,82),(540,178),'⌀48',True),((120,239),(148,239),'14',False),((589,371),(617,371),'14',False),((250,437),(250,477),'20',True)]
  for q,r,t,rot in dims:
   need(exact(q,r,.30),'actual independent dimension line');d=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d[0],-d[1]));arr(r,d)
  yl=300-2*(math.sqrt(61)+4);yr=300+2*(math.sqrt(65)+5)
  for q,r in[((320,82),(320,42)),((512,82),(512,42)),((512,82),(542,82)),((512,178),(542,178)),((120,yl),(120,237)),((148,yl),(148,237)),((589,yr),(589,373)),((617,yr),(617,373)),((180+2*math.sqrt(176),437),(252,437)),((180,477),(252,477))]:need(exact(q,r,.30),'actual exact extension address')
  lead=[]
  for c,u,r,endx,t in[(T((-4,-7)),unit((-1,1)),10,85,'R: ⌀10'),(D((-5,6)),unit((-1,-1)),8,575,'L: ⌀8')]:
   q=plus(c,u,r);el=plus(c,u,47);end=(endx,el[1]);need(exact(q,el,.30)and exact(el,end,.30),'actual radial bore diameter leader');arr(q,(-u[0],-u[1]));lead.append((t,(el[0]+end[0])/2,el[1]-1.5))
   # The horizontal shelf is fully outside the enclosing projected R27 circle; no label/contour crossing.
   co=T((0,0))if t.startswith('R')else D((0,0))
   need(all(math.dist(plus(el,(end[0]-el[0],0),k/100),co)>54+.2 for k in range(101)),'actual shelf outside outer projected contour')
  from centerlines import check_cross,center_segments
  axes=0
  for fn in(F,A,B):
   c1=fn((0,0));c2=fn((96,0))
   for k,l in center_segments((c1[0]-7,c1[1]),(c2[0]+7,c2[1]),anchors=[c1,c2]):need(exact(k,l,.30),'actual main axis');axes+=1
  for fn,pc in((T,(-4,-7)),(D,(-5,6))):
   c=fn((0,0));cc=fn(pc)
   for a,b in[((c[0]-61,c[1]),(c[0]+61,c[1])),((c[0],c[1]-61),(c[0],c[1]+61)),((cc[0]-14,cc[1]),(cc[0]+14,cc[1])),((cc[0],cc[1]-14),(cc[0],cc[1]+14))]:
    an=cc if math.dist(a,b)<50 else c
    for k,l in center_segments(a,b,anchors=[an]):need(exact(k,l,.30),'actual eccentric and outer centerline');axes+=1
  c=VV((0,0))
  for a,b in[((c[0]-55,c[1]),(c[0]+55,c[1])),((c[0],c[1]-45),(c[0],c[1]+55))]:
   for k,l in center_segments(a,b,anchors=[c]):need(exact(k,l,.30),'actual transverse axis');axes+=1
  def data(rows):
   a=np.array([p for p,q in rows],dtype=float); b=np.array([q for p,q in rows],dtype=float);v=b-a;den=np.maximum(1e-20,np.sum(v*v,axis=1));return a,v,den
  def md(q,dat):
   a,v,den=dat;w=np.asarray(q)-a;t=np.clip(np.sum(w*v,axis=1)/den,0,1);d=w-t[:,None]*v;return float(np.sqrt(np.min(np.sum(d*d,axis=1))))
  hatches=[];rears=[]
  for i,fn,g,xx,yy in[(0,A,gs[3],np.arange(.7,96,2.3),np.arange(-26.7,27,.9)),(1,B,gs[4],np.arange(.7,96,2.3),np.arange(-26.7,27,.9)),(2,VV,gs[5],np.arange(-23.3,24,1.3),np.arange(-23.3,24,.9))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rrs=[];sd=data(sec);fd=data(sec+full)
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if md(q,sd)>.4:rrs.append(fn(q))
   need(all(black(q,1)for q in rrs),'actual rear-only visible ink');rears.append(len(rrs));cnt=[0,0];ink=[0,0]
   for x in xx:
    for y in yy:
     X,Y=fn((x,y));Y=round((X+Y)/4)*4-X;y=(fn((0,0))[1]-Y)/2
     if md((x,y),fd)<.45:continue
     if i==0:pt=(y*6/math.sqrt(61),-y*5/math.sqrt(61),x)
     elif i==1:pt=(y*7/math.sqrt(65),-y*4/math.sqrt(65),x)
     else:pt=(y,-x,48)
     j=int(expected(*pt));cnt[j]+=1;ink[j]+=black((X,Y),0)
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
  for t,x,y in [('А-А',216,218),('Б-Б',521,218),('В-В',180,410),*lead]:tx(t,x,y)
  for t,q in marks:tx(t,*q)
  def table(cols,y,rows,dy=11,size=3.5):
   for i in range(len(rows)+1):need(exact((cols[0],y+i*dy),(cols[-1],y+i*dy),.30),'actual table row')
   for x in cols:need(exact((x,y),(x,y+dy*len(rows)),.30),'actual table column')
   for i,row in enumerate(rows):
    for j,t in enumerate(row):tx(t,(cols[j]+cols[j+1])/2,y+8+dy*i)
  table((670,712,764,825),247,[('Пояс','Z','R'),('P','18','24'),('P','30','19'),('P','42','24'),('Q','54','24'),('Q','66','27'),('Q','78','24')],dy=9)
  table((390,430,480,530,585),419,[('Эл.','X','Y','Z'),('L','6','-5','0'),('R','-7','4','96')])
  for t,y in [('P: R=19+5((Z-30)/12)²',230),('Q: R=27-3((Z-66)/12)²',239),('Полюса P (Z; R), не точки кривой:',318),('(18;24), (30;14), (42;24).',327),('Полюса Q (Z; R), не точки кривой:',337),('(54;24), (66;30), (78;24).',346),('Прочие участки цилиндрические.',365)]:tx(t,670,y,True)
  for t,y in [('Координаты центров отверстий, мм',410),('F: плоскость X20, Z44–52, нормаль +X.',465),('Ось Z — от торца L; X вверх на главном',475),('виде, Y направлена к наблюдателю.',484),('Координаты и размеры, мм.',493),('P и Q — изломы уклона на концах.',510)]:tx(t,390,y,True)
  for i,t in enumerate(['1. P и Q — квадратичные поверхности','   вращения с различной кривизной.','2. Отверстия L и R не сообщаются.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']):tx(t,652,455+9*i,True)
  texts=[''.join(chr(c[0])for c in r['chars'])for r in tr];need(not any('Ra 'in t or '±'in t for t in texts),'no inferred roughness or tolerances')
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_quadratic_cubic_station_residual_mm':cubics,'actual_covered_HLR_curve_rows':curved_rows,'actual_PDF_circle_cubic_max_error_mm':circles,'actual_circle_raster_witnesses':2160,'actual_1200dpi_selected_glyphs':checked,'actual_cut_role_arrows':6,'actual_open_stroke_mm':8,'actual_arrow_offset_from_outer_end_mm':2.5,'actual_axis_segments':axes,'actual_independent_dimension_spans':len(dims),'unconfirmed_Ra_tolerance_absent':True,'aux':aux}
def main():
 step=ROOT/'SPURV-0380.step';pdf=ROOT/'SPURV-0380.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 def reject(name,fn):
  print('NEG',name,flush=True)
  try:fn()
  except (AssertionError,ValueError,RuntimeError)as e:neg[name]=str(e)
  else:raise AssertionError('FALSE PASS '+name)
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in('length','P_shift','P_reverse','P_flat','P_wrong','P_facet','Q_shift','Q_reverse','Q_flat','Q_wrong','Q_facet','L_mirror','L_depth','L_r','L_through','L_missing','R_mirror','R_depth','R_r','R_through','R_missing','F_rotate','F_shift','F_length','F_depth','F_missing'):
   f=td/'bad.step';make_model(f,mode)
   if mode in('L_mirror','R_mirror','F_rotate','F_shift'):
    v=cq.importers.importStep(str(f)).val().Volume();need(abs(v-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=v-s.Volume()
   reject('STEP.'+mode,lambda:check_model(f))
  for mode in('missing_rear_A','missing_rear_B','missing_rear_V','missing_hatch_A','missing_hatch_B','missing_hatch_V','reverse_А','reverse_Б','reverse_В','bad_offset','short_stroke','wrong_scale_B','wrong_caption','wrong_cut_station','wrong_length','wrong_OD','wrong_L_d','wrong_R_d','wrong_L_depth','wrong_R_depth','wrong_flat','wrong_P_station','wrong_Q_station','wrong_P_function','wrong_Q_pole','wrong_flat_z','wrong_R_addr','solid_axis','polygon_F','polygon_A','polygon_B','polygon_end','wrong_note'):
   f=td/'bad.pdf';render(step,f,mode);reject('PDF.'+mode,lambda:check_pdf(f,s,gs))
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(322,81,335,83)),('masked_curve',(378,91,382,93)),('masked_table',(744,273,747,276)),('masked_cut',(414,60,418,64))]:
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
 report={'status':'pass','designation':'СПУРВ.0380','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False,'raster_short_segment_rule':'all segments exact vector; below 0.08mm raster sample uses immediate 1-pixel neighbourhood (0.088mm at matrix4), larger segments exact center pixel.'}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
