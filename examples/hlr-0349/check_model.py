"""Independent actual BRep connectivity, external openings, true surfaces, cuts and nominal equality."""
from pathlib import Path
import math,hashlib,itertools
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,read,closed_loops,views
from section_geometry import cut_projection
REQ='db09852b0164ecc46333f631fd0d5bad8bf4cdcd4673b79cecb9d5ab322cf86d'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.0004):return abs(a-b)<t
def classify(c,p):
 c.Perform(gp_Pnt(*map(float,p)),1e-6);r=c.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p);return r==TopAbs_IN
def mat(p):
 x,y,z=p
 return 0<x<124 and 0<y<88 and 0<z<62 and not (
  16<y<28 and 14<z<24 or 60<y<72 and 14<z<24 or 54<x<70 and 36<z<44 or
  (x-62)**2+(y-22)**2<16 and z>10 or (x-29)**2+(y-66)**2<12.25 and z>12)
def points():
 ps=[]
 # Material on both sides of each bounded rectangular wall, avoiding actual cylinder intersection.
 for x in (.1,9,20,45,75,95,123.9):
  for yc in (22,66):
   for y in (yc-6.1,yc-5.9,yc+5.9,yc+6.1):
    for z in (14.1,18,23.9):ps.append((x,y,z))
   for y in (yc-5.9,yc,yc+5.9):
    for z in (13.9,14.1,23.9,24.1):ps.append((x,y,z))
 for y in (.1,8,35,48,80,87.9):
  for x in (53.9,54.1,69.9,70.1):
   for z in (36.1,40,43.9):ps.append((x,y,z))
  for x in (54.1,62,69.9):
   for z in (35.9,36.1,43.9,44.1):ps.append((x,y,z))
 for x,y,r,z0 in ((62,22,4,10),(29,66,3.5,12)):
  for z in (z0+.1,13.8,14.2,23.8,24.2,27,35.8,36.2,43.8,44.2,61.9):
   for a in range(0,360,45):
    t=math.radians(a)
    for dr in (-.11,.11):ps.append((x+(r+dr)*math.cos(t),y+(r+dr)*math.sin(t),z))
  for z in (z0-.1,z0+.1):
   for a in range(0,360,45):
    t=math.radians(a);ps.append((x+.7*r*math.cos(t),y+.7*r*math.sin(t),z))
 # Deliberate intervening material / nonconnections; source includes 22 such exact nominal roles.
 ps.extend([(62,22,18),(62,22,40),(62,22,30),(62,66,30),(62,66,18),(62,66,40),(29,66,30),(29,22,30),(62,22,9.5),(62,22,10.5),(29,66,11.5),(29,66,12.5),(67,22,30),(62,27,30),(33,66,30),(29,70,30),(5,22,18),(119,66,18),(62,5,40),(62,83,40),(62,39,30),(80,45,18)])
 return ps
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def inside(l,p):
 x,y=p;n=0
 for a,b in zip(l,l[1:]):
  if (a[1]>y)!=(b[1]>y) and x<a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]):n+=1
 return n%2==1
def net_area(ls):return sum(area(l)*(-1 if sum(inside(q,l[0]) for q in ls if q is not l)%2 else 1) for l in ls)
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ,'authority bytes'
 s=read(path);exp=635520-1034*math.pi;assert near(s.Volume(),exp,.001),('analytic volume',s.Volume(),exp)
 bb=s.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,124,0,88,0,62)))
 voids=cq.Solid.makeBox(124,88,62).cut(s).Solids();assert len(voids)==2,('actual network components',len(voids))
 # Each component must have exactly intended address samples; exterior air is not part of this bounded complement.
 vc=[BRepClass3d_SolidClassifier(v.wrapped) for v in voids]
 addr={'A':[(.1,22,18),(123.9,22,18),(62,22,18)],'B':[(62,.1,40),(62,87.9,40),(62,22,40)],'C':[(.1,66,18),(123.9,66,18),(29,66,18)],'D':[(62,22,61.9),(62,22,30),(62,22,10.1)],'E':[(29,66,61.9),(29,66,32),(29,66,12.1)]}
 groups=[[] for _ in vc]
 for k,ps in addr.items():
  hits=[i for i,c in enumerate(vc) if all(classify(c,p) for p in ps)]
  assert len(hits)==1,('address component',k,hits);groups[hits[0]].append(k)
 assert sorted(sorted(q) for q in groups)==[['A','B','D'],['C','E']],('actual group topology',groups)
 # Exterior openings from actual complement planar faces. Each address has its own area and location.
 expected={('X',0):(120,120),('X',124):(120,120),('Y',0):(128,),('Y',88):(128,),('Z',62):(math.pi*16,math.pi*12.25)}
 actual={k:[] for k in expected};op=[]
 for v,group in zip(voids,groups):
  ev=14880+490*math.pi if sorted(group)==['C','E'] else 14880+11264+544*math.pi
  assert near(v.Volume(),ev,.001),('actual address void volume',group,v.Volume(),ev)
  for f in v.Faces():
   if f.geomType()!='PLANE':continue
   b=f.BoundingBox();bounds=((b.xmin,b.xmax),(b.ymin,b.ymax),(b.zmin,b.zmax));c=f.Center()
   for i,(l,h) in enumerate(bounds):
    if not near(l,h):continue
    for end in (0,(124,88,62)[i]):
     if near(l,end):
      key=('XYZ'[i],end);assert key in actual,('unexpected exterior opening',key)
      actual[key].append(f.Area());op.append({'plane':key,'center_mm':c.toTuple(),'area_mm2':f.Area(),'group':sorted(group)})
 for key,a in actual.items():
  e=expected[key];assert len(a)==len(e) and all(near(x,y,.001) for x,y in zip(sorted(a),sorted(e))),('external opening areas',key,a,e)
 assert len(op)==8
 cyl=[];floor=[]
 for f in s.Faces():
  g=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   q=g.Cylinder();c=q.Location().Coord();d=q.Axis().Direction().Coord();r=q.Radius();assert near(abs(d[2]),1)
   cyl.append((round(r,6),round(c[0],6),round(c[1],6),round(b.zmin,6),round(b.zmax,6)))
   assert near(f.Area(),2*math.pi*r*(b.zmax-b.zmin),.001)
  elif f.geomType()=='PLANE' and near(b.zmin,b.zmax) and (near(b.zmin,10) or near(b.zmin,12)):
   c=f.Center();floor.append((round(c.x,6),round(c.y,6),round(c.z,6),f.Area()))
  else:assert f.geomType()=='PLANE'
 assert sorted(cyl)==sorted([(4,62,22,10,14),(4,62,22,24,36),(4,62,22,44,62),(3.5,29,66,12,14),(3.5,29,66,24,62)]),('true interrupted cylinder surfaces',cyl)
 assert len(floor)==2
 for x,y,z,ar in floor:assert (x,y,z) in [(62,22,10),(29,66,12)] and near(ar,math.pi*(4 if z==10 else 3.5)**2,.001)
 cl=BRepClass3d_SolidClassifier(s.wrapped);ps=points()
 for p in ps:assert classify(cl,p)==mat(p),('actual material/void witness',p)
 # Independent exact plane areas & analytic half-space volumes from disjoint addresses.
 gs=views(s);sections=[]
 expect={'A':(6048,124*66*62-7440-14880-8448-762*math.pi),'B':(6040,124*22*62-7440-2816-245*math.pi),'C':(4240,62*88*62-14880-5632-762*math.pi)}
 for k,(a,v) in expect.items():
  g=gs[k];l=closed_loops(g['section']);aa=net_area(l)
  assert near(aa,a,.01) and near(g['remaining_volume_mm3'],v,.001),('actual full cuts',k,aa,a,g['remaining_volume_mm3'],v)
  sections.append({'section':k,'actual_area_mm2':aa,'analytic_area_mm2':a,'actual_halfspace_mm3':g['remaining_volume_mm3'],'analytic_halfspace_mm3':v,'closed_loops':len(l)})
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':exp,'actual_network_groups':groups,'actual_void_component_volumes_mm3':[v.Volume() for v in voids],'actual_exterior_openings':op,'actual_interrupted_cylinders':cyl,'actual_floors':floor,'actual_material_probes':len(ps),'sections':sections,'manufacturing_release_allowed':False}
