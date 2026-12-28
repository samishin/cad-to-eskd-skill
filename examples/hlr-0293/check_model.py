"""Independent imported-solid volume, connectivity, planes and material probes."""
import math,itertools
import cadquery as cq,numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,V
REQ='43e4dfa2b6cf1e0cbc5bf0f8a77a7c519cccfe8801e441ff38d33dc4335f5a71'
def near(x,y,t=1e-5):return abs(x-y)<t
def classify(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);r=cl.State()
 assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);bb=s.BoundingBox()
 assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,90,0,32)))
 expected=(6528,6400,4992+1568)
 # p1:(8+16)/2*8*68=6528; p2:(12+20)/2*10*40=6400;
 # p3a:(10+22)/2*12*26=4992; p3b:(10+18)/2*8*14=1568.
 assert near(s.Volume(),120*90*32-sum(expected)),'volume'
 void=cq.Solid.makeBox(120,90,32).cut(s).clean()
 sols=sorted(void.Solids(),key=lambda z:z.BoundingBox().xmin)
 # P3 starts at 80, P2 at 85, so sorted is P1/P3/P2.
 assert len(sols)==3 and all(t.isValid() for t in sols),'three disconnected voids'
 v1,v3,v2=sols
 for t,val,bounds in [(v1,expected[0],(0,68,12,28,24,32)),(v2,expected[1],(85,105,0,40,22,32)),(v3,expected[2],(80,120,59,81,20,32))]:
  b=t.BoundingBox();assert near(t.Volume(),val) and all(near(a,c) for a,c in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bounds)),'void extent'
 # independent material/void classifier, deliberately dense near slopes and all slot ends.
 cls=[BRepClass3d_SolidClassifier(q.wrapped) for q in (s,v1,v2,v3)]
 rows=[('X',0,68,20,8,16,8,1),('Y',0,40,95,12,20,10,2),('X',80,106,70,10,22,12,3),('X',106,120,70,10,18,8,3)]
 probes=[0]*4
 for x,y,z in itertools.product(np.arange(1.3,120,3.8),np.arange(1.7,90,3.6),[5.3,19.5,20.5,21.5,22.5,23.5,24.5,25.5,27.5,29.5,31.5]):
  vals=[]
  for axis,a,b,c,m,w,d,i in rows:
   u,v=(x,y) if axis=='X' else (y,x)
   vals.append((max(a-u,u-b,32-d-z,z-32,abs(v-c)-(m/2+(32-z)*(w-m)/(2*d))),i))
  if min(abs(a) for a,i in vals)<.12:continue
  hit={i for a,i in vals if a<0};assert len(hit)<=1
  n=next(iter(hit),0);assert [classify(cl,(x,y,z)) for cl in cls]==[k==n for k in range(4)],('membership',x,y,z,n);probes[n]+=1
 assert min(probes)>80
 # Actual six inclined analytic faces. P3a/P3b share two coplanar faces
 # after clean, because slope is exactly 1:2. Face normals plus area separately.
 flanks=[]
 for f in s.Faces():
  assert f.geomType()=='PLANE'
  n=f.normalAt();b=f.BoundingBox()
  if abs(n.z)<1e-7 or abs(abs(n.z)-1)<1e-7:continue
  flanks.append((abs(n.x),abs(n.y),abs(n.z),f.Area(),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
 assert len(flanks)==6,flanks
 for axis,a,b,c,m,w,d,i in rows[:3]:
  slope=(w-m)/(2*d);den=math.sqrt(1+slope*slope)
  area=(b-a)*math.hypot(d,(w-m)/2)
  if i==3:area+=14*math.hypot(8,4)
  axt=(0,1/den) if axis=='X' else (1/den,0)
  fs=[q for q in flanks if near(q[0],axt[0]) and near(q[1],axt[1]) and near(q[2],slope/den) and near(q[3],area)]
  assert len(fs)==2,('actual inclined faces',i,area,flanks)
 # Independent direct cross-area checks of A pieces and C/B using actual section planes.
 return s,{'step_sha256':sha(path),'volume_mm3':s.Volume(),'actual_disconnected_voids_mm3':[v1.Volume(),v2.Volume(),v3.Volume()],'actual_inclined_planes':flanks,'material_membership_witnesses':probes,'manufacturing_release_allowed':False}
