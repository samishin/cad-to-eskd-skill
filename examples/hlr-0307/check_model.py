"""Independent actual section geometry, connectivity and local measured normal thickness."""
import math,itertools,hashlib
import cadquery as cq,numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,V,stations,normal_section,closed_loops
REQ='ce42a18816ad8804856a073da77bd26c0e3644db61b33b84478839144ee5b790'
EXPECTED=[([22,18,7],[18,14,5]),([24,18,5],[20,14,3]),([22,19,7],[18,15,5]),([9],[7]),([10],[8])]
def near(x,y,t=.0004):return abs(x-y)<t
def classify(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);r=cl.State()
 assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def sdf(p,shape):
 x,y=p
 if len(shape)==1:return math.hypot(x,y)-shape[0]
 w,h,r=shape;a=abs(x)-(w/2-r);b=abs(y)-(h/2-r)
 return math.hypot(max(a,0),max(b,0))+min(max(a,b),0)-r
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def expected_area(shape):
 if len(shape)==1:return math.pi*shape[0]**2
 w,h,r=shape;return w*h-(4-math.pi)*r*r
def normal_ray(s,p,n):
 c=s.intersect(cq.Edge.makeLine(p+n*.4,p-n*5))
 es=c.Edges();assert len(es)==1,('local normal ray segment',len(es),p.toTuple());return es[0].Length()
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);bb=s.BoundingBox()
 assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,102,-12,105,-10,10))),'actual solid bounds'
 # Fixed canonical STEP reference volume gate; no geometric tolerance assigned.
 assert near(s.Volume(),22659.40446950073,.05),'actual imported volume'
 # Validate nominal end openings through actual two annular cap faces.
 ends=[]
 for f in s.Faces():
  if f.geomType()!='PLANE':continue
  p=f.Center().toTuple();n=f.normalAt().toTuple()
  if abs(p[0])<1e-5 and abs(n[0]+1)<1e-6:want=math.pi*(9**2-7**2);ends.append(('start',f.Area()))
  elif abs(p[1]-105)<1e-5 and abs(n[1]-1)<1e-6:want=math.pi*(10**2-8**2);ends.append(('end',f.Area()))
  else:continue
  assert abs(f.Area()-want)<1e-5 and len(f.innerWires())==1,'actual annular opening'
 assert len(ends)==2
 # Actual sections at five independent planes and actual intermediate family change.
 st=stations();cl=BRepClass3d_SolidClassifier(s.wrapped);sections=[];nprobes=0
 for (C,n,u),(outer,inner) in zip(st,EXPECTED):
  v=n.cross(u);g=normal_section(s,C,n,u);loops=sorted(closed_loops(g['section']),key=area,reverse=True)
  assert len(loops)==2
  row={'center':C.toTuple(),'normal':n.toTuple(),'loci':[]}
  for l,sh in zip(loops,[outer,inner]):
   err=max(abs(sdf(p,sh)) for p in l);ar=area(l);want=expected_area(sh)
   assert err<.0004 and abs(ar-want)<.03,('section shape locus/area',C.toTuple(),sh,err,ar,want)
   row['loci'].append({'nominal':sh,'max_point_distance_mm':err,'sampled_area_mm2':ar,'analytic_area_mm2':want,'samples':len(l)})
  # Material membership from independent rounded-rectangle/circular equations.
  for deg in range(0,360,45):
   q=math.radians(deg);ray=(math.cos(q),math.sin(q))
   # independent bisection of the true authorial planar profiles.
   rr=[]
   for sh in [inner,outer]:
    lo,hi=0,30
    for _ in range(32):
     m=(lo+hi)/2
     if sdf((ray[0]*m,ray[1]*m),sh)<0:lo=m
     else:hi=m
    rr.append((lo+hi)/2)
   for rad,yes in [(rr[0]-.2,False),((rr[0]+rr[1])/2,True),(rr[1]+.2,False)]:
    p=C+u*(rad*ray[0])+v*(rad*ray[1]);assert classify(cl,p.toTuple())==yes,('actual section membership',p.toTuple());nprobes+=1
  sections.append(row)
 # Independent sampled local thickness along actual outer surface normal at
 # representative control points. No constant or global bound claim.
 fs=s.Faces();gauge=[]
 for i,(C,n,u) in enumerate(st[:3]):
  v=n.cross(u);w,h,r=EXPECTED[i][0]
  targets=[(w/2,1),(-w/2,-1),(2,h/2),(-2,-h/2),(w/2-r+r*math.cos(.7),h/2-r+r*math.sin(.7))]
  for x,y in targets:
   p=C+u*x+v*y;vrt=cq.Vertex.makeVertex(*p.toTuple());cand=[]
   for f in fs:
    b=f.BoundingBox()
    if not(b.xmin-.001<=p.x<=b.xmax+.001 and b.ymin-.001<=p.y<=b.ymax+.001 and b.zmin-.001<=p.z<=b.zmax+.001):continue
    if f.distance(vrt)<.0004:cand.append(f)
   assert cand,('actual outer surface not found',i,p)
   nn=cand[0].normalAt(p)
   assert classify(cl,(p-nn*.15).toTuple()) and not classify(cl,(p+nn*.15).toTuple()),'actual outward surface normal'
   g=normal_ray(s,p,nn);assert 0.5<g<4.0,('actual local wall measurement',g)
   gauge.append({'station':i,'point_mm':p.toTuple(),'normal':nn.toTuple(),'measured_mm':g})
 # Actual absence of internal bulkhead along 3 selected centerline legs and
 # actual curved connector; not a flow/pressure claim.
 openp=[(x,0,0) for x in (1,10,19,21,30,37.5,50,54)]
 openp += [(55+35*math.sin(q),35-35*math.cos(q),0) for q in np.linspace(.05,math.pi/2-.05,12)]
 openp += [(90,y,0) for y in (36,42.5,49,51,60,67.5,80,84,86,95,104)]
 assert all(not classify(cl,p) for p in openp),'actual centerline obstruction'
 # Actual two normal loci can be intersected without fabricated tangent claim.
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'actual_end_annular_faces':ends,'normal_sections':sections,'actual_section_material_probes':nprobes,'actual_local_normal_thickness':gauge,'sampled_thickness_min_max_mm':[min(q['measured_mm'] for q in gauge),max(q['measured_mm'] for q in gauge)],'centerline_void_probes':len(openp),'constant_thickness_claim':False,'manufacturing_release_allowed':False}
