"""Independent imported-solid analytic void volumes, geometry and material connectivity."""
import math,itertools,hashlib
import cadquery as cq,numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,V
REQ='c401f8f61e9aebd95f800b3bf08755035e8cb6bb8d10c9731cf9232bdc11dfb3'
def near(x,y,t=.0004):return abs(x-y)<t
def classify(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);r=cl.State()
 assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def box_sdf(p,b):
 return max(max(a-x,x-z) for x,(a,z) in zip(p,b))
def rr(x,y,cx,cy,w,h,r):
 a=abs(x-cx)-(w/2-r);b=abs(y-cy)-(h/2-r)
 return math.hypot(max(a,0),max(b,0))+min(max(a,b),0)-r
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);bb=s.BoundingBox()
 assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,30))),'actual bounds'
 a1=1600-(4-math.pi)*16;a2=1600-(4-math.pi)*36
 ach=60-(4-math.pi);abr=24-(4-math.pi)/2
 v1=11*a1+10*ach+2*abr;v2=8*a2
 bvol=120*80*18+36*10*12+36*10*7
 assert near(s.Volume(),bvol-v1-v2),'independent analytic volume'
 # Independently declared base with two true separate caps, not imported generator.
 base=cq.Solid.makeBox(120,80,18).fuse(cq.Solid.makeBox(36,10,12,V(14,0,18))).fuse(cq.Solid.makeBox(36,10,7,V(72,70,18))).clean()
 assert s.cut(base).Volume()<1e-5
 voids=sorted(base.cut(s).clean().Solids(),key=lambda z:z.BoundingBox().xmin)
 assert len(voids)==2 and all(z.isValid() for z in voids),'separate K1+K3 and K2 voids'
 for t,v,bnd in zip(voids,[v1,v2],[(12,52,0,52,7,24),(68,108,28,68,10,18)]):
  b=t.BoundingBox();assert near(t.Volume(),v) and all(near(q,x) for q,x in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bnd)),('connected void extents',t.Volume(),v)
 # Actual pocket cylindrical walls and channel rounded aperture. Lower channel
 # corners extend through bridge y10..12; upper corners end at y10.
 cyl=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':
   assert f.geomType()=='PLANE'
   continue
  c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
  cyl.append((c.Radius(),p.X(),p.Y(),p.Z(),abs(d.X()),abs(d.Y()),abs(d.Z()),b.ymin,b.ymax,b.zmin,b.zmax))
 assert len(cyl)==12,('actual cylinders',len(cyl))
 for cx,cy,z,r in [(32,32,7,4),(88,48,10,6)]:
  for x,y in itertools.product((cx-20+r,cx+20-r),(cy-20+r,cy+20-r)):
   assert sum(near(q[0],r) and near(q[1],x) and near(q[2],y) and q[6]>.9999 and near(q[9],z) and near(q[10],18) for q in cyl)==1,('true pocket radius cylinder',cx,x,y)
 for x,z in itertools.product((29,33),(15,23)):
  assert sum(near(q[0],1) and near(q[1],x) and near(q[3],z) and q[5]>.9999 and near(q[7],0) and near(q[8],12 if z==15 else 10) for q in cyl)==1,('true channel radius cylinder',x,z)
 # True planes for bottom floors and upper lip roofs, physically separated.
 for z,wanted in [(7,a1),(10,a2),(30,36*10),(25,36*10)]:
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z)]
  assert sum(near(f.Area(),wanted) for f in fs)==1,('actual separate planar floor/roof',z,wanted,[f.Area() for f in fs])
 cls=[BRepClass3d_SolidClassifier(q.wrapped) for q in [s,*voids]];counts=[0,0,0,0]
 for x,y,z in itertools.product(np.arange(1.3,120,5.1),np.arange(1.7,80,4.7),[2.3,6.3,8.3,11.3,13.3,15.3,17.3,20.3,23.3,27.3]):
  p=(x,y,z)
  b0=min(box_sdf(p,[(0,120),(0,80),(0,18)]),box_sdf(p,[(14,50),(0,10),(18,30)]),box_sdf(p,[(72,108),(70,80),(18,25)]))
  k1=max(rr(x,y,32,32,40,40,4),7-z,z-18)
  k2=max(rr(x,y,88,48,40,40,6),10-z,z-18)
  ch=max(rr(x,z,31,19,6,10,1),-y,y-22)
  if min(abs(a) for a in (b0,k1,k2,ch))<.2:continue
  e=3 if b0>0 else 1 if min(k1,ch)<0 else 2 if k2<0 else 0
  assert [classify(cl,p) for cl in cls]==[e==i for i in range(3)],('actual material/void membership',p,e);counts[e]+=1
 # Actual K3 through first lip and bridge into first pocket. Second roof and
 # pocket must remain physically separate; no claim of flow/function.
 probes=[]
 for y in (.5,3,6,9,10.5,11.5,12.5,15,20,30,40):
  p=(31.,y,16.);assert classify(cls[1],p) and not classify(cls[0],p) and not classify(cls[2],p);probes.append(p)
 for y in (1,5,9):
  for z in (26,28):
   p=(31.,y,z);assert classify(cls[0],p);probes.append(p)
 for p in [(88,75,20),(88,75,23),(31,11,12),(60,35,15),(60,40,12),(88,60,15)]:
  if p==(88,60,15):assert classify(cls[2],p) and not classify(cls[1],p)
  else:assert classify(cls[0],p)
  probes.append(p)
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':bvol-v1-v2,'actual_disconnected_voids_mm3':[t.Volume() for t in voids],'analytic_voids_mm3':[v1,v2],'true_cylinders':cyl,'material_void_probe_counts':counts,'actual_connection_witnesses':probes,'manufacturing_release_allowed':False}
