"""Actual six cylindrical surfaces, normal gauge, tangent faces and corner voids."""
import math,itertools,hashlib
import cadquery as cq,numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,V
REQ='2fb70d63e6262f3c4476f2c35c097e444091e4f23e232f658b368a6925bc708e'
def near(x,y,t=2e-5):return abs(x-y)<t
def classify(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);r=cl.State()
 assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def normal_ray(s,p,q):
 c=s.intersect(cq.Edge.makeLine(V(*p),V(*q)))
 es=c.Edges();assert len(es)==1,('normal thickness edge',p,q,len(es));return es[0].Length()
ROWS=[('N',18,104,34,3),('E',8,72,26,5),('W',15,62,20,4)]
def world(side,u,l,z):
 if side=='N':return (l,85+u,z)
 if side=='E':return (120+u,l,z)
 return (-u,l,z)
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);bb=s.BoundingBox()
 assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-6,127,0,90,0,34)))
 volume=120*85*2+sum((b-a)*(math.pi*((r+2)**2-r*r)/4+2*(h-r-2)) for _,a,b,h,r in ROWS)
 assert near(s.Volume(),volume),'exact analytic volume'
 cyl=[]
 for f in s.Faces():
  if f.geomType()=='PLANE':continue
  assert f.geomType()=='CYLINDER'
  c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
  cyl.append((c.Radius(),p.X(),p.Y(),p.Z(),abs(d.X()),abs(d.Y()),abs(d.Z()),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,f.Area()))
 assert len(cyl)==6
 for side,a,b,h,r in ROWS:
  for rad in (r,r+2):
   zc=r+2
   if side=='N':want=(rad,a,85,zc,1,0,0,a,b,85,85+rad,zc-rad,zc,math.pi/2*rad*(b-a))
   elif side=='E':want=(rad,120,b,zc,0,1,0,120,120+rad,a,b,zc-rad,zc,math.pi/2*rad*(b-a))
   else:want=(rad,0,a,zc,0,1,0,-rad,0,a,b,zc-rad,zc,math.pi/2*rad*(b-a))
   assert sum(all(near(x,y) for x,y in zip(z,want)) for z in cyl)==1,('true analytic cylinder',want)
  # two true planar tangents of exact axial span and wall height.
  for u in (r,r+2):
   fs=[]
   for f in s.Faces():
    if f.geomType()!='PLANE':continue
    q=f.BoundingBox()
    if side=='N':v=(q.ymin,q.ymax,q.xmin,q.xmax,q.zmin,q.zmax)
    elif side=='E':v=(q.xmin-120,q.xmax-120,q.ymin,q.ymax,q.zmin,q.zmax)
    else:v=(-q.xmax,-q.xmin,q.ymin,q.ymax,q.zmin,q.zmax)
    want=(85+u,85+u,a,b,r+2,h) if side=='N' else (u,u,a,b,r+2,h)
    if all(near(x,y) for x,y in zip(v,want)):fs.append(f)
   assert len(fs)==1 and near(fs[0].Area(),(b-a)*(h-r-2)),'true wall tangent face'
 cl=BRepClass3d_SolidClassifier(s.wrapped);gauge=[];probes=0;void=0
 for side,a,b,h,r in ROWS:
  zc=r+2
  for l in (a+.4,(a+b)/2,b-.4):
   for deg in (3,12,24,36,48,60,72,84,87):
    th=math.radians(deg);p=lambda rad:world(side,rad*math.sin(th),l,zc-rad*math.cos(th))
    v=normal_ray(s,p(r-.5),p(r+2.5));assert near(v,2);gauge.append(v)
    for rad in (r-.3,r+.4,r+1.6,r+2.3):
     yes=r<rad<r+2;assert classify(cl,p(rad))==yes;probes+=1
   for z in (zc+.4,(zc+h)/2,h-.4):
    p=lambda u:world(side,u,l,z)
    v=normal_ray(s,p(r-.5),p(r+2.5));assert near(v,2);gauge.append(v)
  # Real open corner/free-end reliefs. Probe outside each wall span
  # both curved and straight region to ensure no inter-wall bridging.
  span_range=(120 if side=='N' else 85)
  for l in (a-.3,a/2,b+.3,(b+span_range)/2):
   for deg in (15,45,75):
    th=math.radians(deg);p=world(side,(r+1)*math.sin(th),l,zc-(r+1)*math.cos(th))
    assert not classify(cl,p),('open relief bend material',side,l,p);void+=1
   for z in (zc+.5,(zc+h)/2,h-.5):
    assert not classify(cl,world(side,r+1,l,z)),('open relief wall material',side,l,z);void+=1
 for x,y in itertools.product((.4,60,119.6),(.4,42,84.6)):
  v=normal_ray(s,(x,y,-.4),(x,y,2.4));assert near(v,2);gauge.append(v)
  for z in (.3,1.7,-.3,2.3):assert classify(cl,(x,y,z))==(0<z<2);probes+=1
 return s,{'step_sha256':sha(path),'volume_mm3':s.Volume(),'analytic_volume_mm3':volume,'actual_cylinders':cyl,'actual_normal_gauge_samples':len(gauge),'normal_gauge_min_max_mm':[min(gauge),max(gauge)],'independent_solid_probes':probes,'corner_relief_void_probes':void,'manufacturing_release_allowed':False}
