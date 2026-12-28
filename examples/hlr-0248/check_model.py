"""Actual imported BRep common of cylinder and solid; oriented UV wires, physical membership/area check."""
from geometry import ROOT,sha,read,cq,V
import math,json
import numpy as np
class Polygon:
 def __init__(self,pts):
  self.a=np.array(pts[:-1]);self.b=np.array(pts[1:]);self.area=abs(np.sum(self.a[:,0]*self.b[:,1]-self.a[:,1]*self.b[:,0]))/2
 def crossings(self,x):
  a,b=self.a,self.b
  t=((a[:,0]<=x)&(b[:,0]>x))|((b[:,0]<=x)&(a[:,0]>x))
  a,b=a[t],b[t]
  z=a[:,1]+(x-a[:,0])*(b[:,1]-a[:,1])/(b[:,0]-a[:,0])
  return sorted(z.tolist())
 def contains(self,x,u):
  return sum(q>u for q in self.crossings(x))%2==1
 def distance(self,x,u):
  v=self.b-self.a;d=np.array([x,u])-self.a
  t=np.clip(np.sum(d*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
  return float(np.min(np.linalg.norm(d-t[:,None]*v,axis=1)))
 def voids(self,x,period):
  a=[0]+self.crossings(x)+[period];return [(u,v) for u,v in zip(a,a[1:]) if v-u>1e-6 and not self.contains(x,(u+v)/2)]

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.Geom import Geom_CylindricalSurface
from OCP.gp import gp_Ax3,gp_Pnt,gp_Dir
from OCP.BRepAdaptor import BRepAdaptor_Curve2d,BRepAdaptor_Surface
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.TopAbs import TopAbs_REVERSED,TopAbs_IN
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
REQHASH='1c947ccd080166e816c92d57e211ac89fedb3da082ada269e94051e4ee29bc35'
REQ=json.loads((ROOT/'requirements.json').read_text())
L=REQ['length_mm'];B=REQ['channel_center_radius_mm']
SPEC=[(q['x_center_start_mm'],q['x_center_end_mm'],q['pitch_mm'],q['sign'],q['start_phase_deg'],q['normal_profile_radius_mm']) for q in REQ['channels']]
# Independent analytic frame from authority, not CAD constructor.
def ctr(q,x):
 x0,x1,p,h,phi,r=q;ang=math.radians(phi+360*h*(x-x0)/p)
 return V(x,B*math.cos(ang),B*math.sin(ang))
def tangent(q,x):
 a=ctr(q,x);omega=2*math.pi*q[3]/q[2]
 return V(1,-omega*a.z,omega*a.y).normalized()
def uv_face(s,r):
 ax=gp_Ax3(gp_Pnt(0,0,0),gp_Dir(1,0,0),gp_Dir(0,1,0))
 surf=Geom_CylindricalSurface(ax,r)
 cyl=cq.Face(BRepBuilderAPI_MakeFace(surf,0,2*math.pi,0,L,1e-7).Face())
 q=cyl.intersect(s)
 assert q.isValid() and len(q.Faces())==1,'actual cylinder common'
 f=q.Faces()[0];assert f.geomType()=='CYLINDER' and len(f.Wires())==1
 wire=f.Wires()[0];ex=BRepTools_WireExplorer(wire.wrapped,f.wrapped)
 pts=[];types=[]
 while ex.More():
  e=ex.Current();c=BRepAdaptor_Curve2d(e,f.wrapped);a,b=c.FirstParameter(),c.LastParameter()
  n=max(2,math.ceil(cq.Edge(e).Length()/.16))
  ts=np.linspace(a,b,n+1)
  if e.Orientation()==TopAbs_REVERSED:ts=ts[::-1]
  path=[(float(c.Value(t).Y()),float(c.Value(t).X())*r) for t in ts]
  assert all(-.0001<=x<=L+.0001 and -.0001<=u<=2*math.pi*r+.0001 for x,u in path)
  if pts:assert math.dist(pts[-1],path[0])<.0001,'UV seam chain'
  pts.extend(path[:-1]);pts.append(path[-1]);types.append(cq.Edge(e).geomType());ex.Next()
 assert math.dist(pts[0],pts[-1])<.0001
 poly=Polygon(pts);assert abs(poly.area-f.Area())<.015,('map area',poly.area,f.Area())
 return pts,poly,{'area_BRep':f.Area(),'area_map':poly.area,'edge_count':len(types),'edge_types':types,'sample_count':len(pts),'radius':r}
def check_model(path,requirements=ROOT/'requirements.json'):
 assert sha(requirements)==REQHASH,'authority'
 assert B==REQ['bore_diameter_mm']/2 and L==88
 s=read(path);assert s.isValid() and len(s.Solids())==1
 classifier=BRepClass3d_SolidClassifier(s.wrapped)
 def inside(q):
  classifier.Perform(q.toPnt(),1e-6)
  return classifier.State()==TopAbs_IN or classifier.IsOnAFace()
 fs=s.Faces();assert sorted(f.geomType() for f in fs)==['BSPLINE']*2+['CYLINDER']*2+['PLANE']*7,'profile topology'
 cylinders=[];planes=[]
 for f in fs:
  a=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cylinders.append(c.Radius());assert abs(abs(c.Axis().Direction().X())-1)<1e-7
  elif f.geomType()=='PLANE':planes.append(f)
 assert sorted(cylinders)==[20.,32.]
 bb=s.BoundingBox();assert abs(bb.xmin)<1e-6 and abs(bb.xmax-88)<1e-6 and abs(bb.ymax-30)<1e-6
 # actual halfplane cap normals + center on analytic finite cap
 cap_records=[];probes=[]
 for spec in SPEC:
  start,end,p,h,phi,r=spec
  for x,direction in [(start,1),(end,-1)]:
   c=ctr(spec,x);t=tangent(spec,x);rad=V(0,c.y,c.z).normalized();q=c+rad*r/2
   caps=[f for f in planes if abs(abs(f.normalAt().dot(t))-1)<1e-6 and abs((f.Center()-c).dot(t))<1e-5]
   assert len(caps)==1,('cap plane',spec,x)
   f=caps[0];cap_records.append({'x_center':x,'normal':list(f.normalAt().toTuple()),'center_plane_error':abs((f.Center()-c).dot(t))})
   probes += [(q+t*direction*.05,False),(q-t*direction*.05,True)]
  # true material/void around normal section radial/angular coordinates
  for x in np.linspace(start+2,end-2,33):
   c=ctr(spec,x);t=tangent(spec,x);rad=V(0,c.y,c.z).normalized();other=t.cross(rad).normalized()
   for theta in np.linspace(-math.pi*.38,math.pi*.38,9):
    u=rad*math.cos(theta)+other*math.sin(theta)
    probes.extend([(c+u*(r-.04),False),(c+u*(r+.04),True)])
 for x in [4,41,84]:
  for theta in np.linspace(0,2*math.pi,40,endpoint=False):probes.append((V(x,21*math.cos(theta),21*math.sin(theta)),True))
 assert all(inside(q)==want for q,want in probes),'physical normal/cap/gap probe'
 pts,poly,meta=uv_face(s,20.75)
 # membership independent of clipping/curve sampling; exclude points within .04 of contour.
 tested=0
 for x in np.linspace(.7,87.3,25):
  for phi in np.linspace(.013,2*math.pi-.013,44):
   if poly.distance(x,20.75*phi)<.04:continue
   assert poly.contains(x,20.75*phi)==inside(V(x,20.75*math.cos(phi),20.75*math.sin(phi))),'actual cylinder map membership'
   tested+=1
 fits=[]
 # Recover phase slopes independently from exact common sections near groove floor.
 for spec in SPEC:
  start,end,p,h,phi,r=spec;rr=20+r-.04
  _,q,_=uv_face(s,rr)
  xs=np.linspace(start+2,end-2,31);ph=[]
  for x in xs:
   # void intervals of vertical slice; merge wrapped pair using circular mean
   ls=q.voids(x,2*math.pi*rr)
   assert len(ls) in (1,2),'one local channel'
   mids=[((u+v)/2/rr,v-u) for u,v in ls]
   ph.append(math.atan2(sum(math.sin(a)*w for a,w in mids),sum(math.cos(a)*w for a,w in mids)))
  un=np.unwrap(ph);slope,intercept=np.polyfit(xs,un,1)
  phase=(math.degrees(slope*start+intercept))%360
  assert abs(slope-h*2*math.pi/p)<.00015 and abs((phase-phi+180)%360-180)<.15,('measured slope/phase',slope,phase)
  fits.append({'pitch':2*math.pi/abs(slope),'sign':int(np.sign(slope)),'start_phase_deg':phase,'stations':len(xs)})
 return s,{'step_sha256':sha(path),'faces':len(fs),'physical_witnesses':len(probes),'cap_records':cap_records,'cylindrical_section':meta,'membership_witnesses':tested,'phase_fits':fits,'manufacturing_release_allowed':False},pts
if __name__=='__main__':
 s,r,p=check_model(ROOT/'SPURV-0248.step');print(json.dumps(r,indent=2))
