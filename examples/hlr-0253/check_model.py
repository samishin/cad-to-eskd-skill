"""Independent actual BRep check against explicit authorial, non-production authority."""
from pathlib import Path
import math,json,itertools
import cadquery as cq,numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,V
def near(x,y,t=.0004):return abs(x-y)<t
def rounded_area(w,h,r):return w*h-(4-math.pi)*r*r
def sdf(x,y,x0,x1,y0,y1,r):
 a=abs(x-(x0+x1)/2)-((x1-x0)/2-r);b=abs(y-(y0+y1)/2)-((y1-y0)/2-r)
 return math.hypot(max(a,0),max(b,0))+min(max(a,b),0)-r
def sd_box(x,y,z,x0,x1,y0,y1,z0,z1):
 return max(x0-x,x-x1,y0-y,y-y1,z0-z,z-z1)
def classify(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);state=cl.State()
 assert state in (TopAbs_IN,TopAbs_OUT),('near boundary',p)
 return state==TopAbs_IN
def check_model(path,req=None):
 req=ROOT/'requirements.json' if req is None else Path(req)
 assert sha(req)==REQHASH,'authority revision changed'
 s=read(path);bb=s.BoundingBox()
 assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,112,0,72,0,48)))
 a1=rounded_area(37,46,4);a2=rounded_area(39,38,6);aw=rounded_area(24,14,3)
 v1=a1*32+aw*13;v2=a2*25
 solidvol=112*72*48-v1-v2
 assert near(s.Volume(),solidvol),'actual solid volume'
 outer=cq.Solid.makeBox(112,72,48);void=outer.cut(s).clean();sol=sorted(void.Solids(),key=lambda d:d.BoundingBox().xmin)
 assert len(sol)==2 and all(t.isValid() for t in sol),'exact internal void connectivity: two independent chambers'
 left,right=sol
 assert near(left.Volume(),v1) and near(right.Volume(),v2),'exact distinct void volumes'
 l,r=left.BoundingBox(),right.BoundingBox()
 assert all(near(x,y) for x,y in zip((l.xmin,l.xmax,l.ymin,l.ymax,l.zmin,l.zmax),(12,49,0,59,16,48)))
 assert all(near(x,y) for x,y in zip((r.xmin,r.xmax,r.ymin,r.ymax,r.zmin,r.zmax),(61,100,17,55,23,48)))
 # True analytic cylinders; axis, centers, nominal radius and bounded axial extent.
 actual=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
  if abs(d.Z())>.999999:actual.append(('Z',p.X(),p.Y(),c.Radius(),b.zmin,b.zmax))
  elif abs(d.Y())>.999999:actual.append(('Y',p.X(),p.Z(),c.Radius(),b.ymin,b.ymax))
  else:raise AssertionError('unexpected cylinder axis')
 expected=[]
 for x0,x1,y0,y1,z,r0 in [(12,49,13,59,16,4),(61,100,17,55,23,6)]:
  expected.extend(('Z',x,y,r0,z,48) for x,y in itertools.product((x0+r0,x1-r0),(y0+r0,y1-r0)))
 expected.extend(('Y',x,z,3,0,13) for x,z in itertools.product((21,39),(27,35)))
 assert len(actual)==len(expected)==12
 for row in expected:
  assert sum(row[0]==q[0] and all(near(a,b) for a,b in zip(row[1:],q[1:])) for q in actual)==1,('true analytic cylinder',row,actual)
 # Authored flatness / roughness targets are real separate planes, not inferred.
 floors=[]
 for z,area in [(0,112*72),(16,a1),(23,a2)]:
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.BoundingBox().zmin,z) and near(f.BoundingBox().zmax,z)]
  assert len(fs)==1 and near(fs[0].Area(),area),('target plane',z,len(fs))
  floors.append({'z_mm':z,'area_mm2':fs[0].Area()})
 # Independently signed rounded-rectangle solid and void membership; reject if near boundaries.
 cl=[BRepClass3d_SolidClassifier(t.wrapped) for t in (s,left,right)];witness=[0,0,0]
 for x,y,z in itertools.product(np.linspace(2,110,24),np.linspace(2,70,16),np.linspace(2,46,13)):
  q1=max(sdf(x,y,12,49,13,59,4),16-z,z-48)
  q2=max(sdf(x,y,61,100,17,55,6),23-z,z-48)
  qw=max(sdf(x,z,18,42,24,38,3),-y,y-13.25)
  ql=min(q1,qw)
  if min(abs(ql),abs(q2))<.22 or abs(y-13)<.28:continue
  exp=[ql>0 and q2>0,ql<0,q2<0]
  assert sum(exp)==1
  obs=[classify(c,(x,y,z)) for c in cl]
  assert obs==exp,('independent membership',x,y,z,exp,obs)
  witness[exp.index(True)]+=1
 assert min(witness)>100
 # Independent halfspace boolean vs exact analytic partial areas for retained volumes.
 boxA=cq.Solid.makeBox(114,38,50,V(-1,36,-1));boxB=cq.Solid.makeBox(31,74,50,V(-1,-1,-1))
 va=s.intersect(boxA).Volume();vb=s.intersect(boxB).Volume()
 ea=112*36*48-a1*32/2-a2*25/2
 partial=18*46-2*(16-4*math.pi)
 eb=30*72*48-partial*32-aw*13/2
 assert near(va,ea) and near(vb,eb),('actual halfspace volumes',va,vb,ea,eb)
 return s,{'step_sha256':sha(path),'solid_count':1,'volume_mm3':s.Volume(),'actual_disconnected_voids_mm3':[left.Volume(),right.Volume()],'analytic_voids_mm3':[v1,v2],'physical_membership_witnesses':sum(witness),'material_left_right':witness,'actual_cylinders':actual,'target_planes':floors,'retained_halfspace_volumes_mm3':[va,vb],'analytic_halfspace_volumes_mm3':[ea,eb],'manufacturing_release_allowed':False}
REQHASH='f1d5b745dca9bd576b1e0bea725aa409d45cb397a45b9025a33462ac04539fe8'
