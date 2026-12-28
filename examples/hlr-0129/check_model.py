"""Independent actual STEP surface and geometric wire checks; no force data."""
import math
import numpy as np
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,R,sha,read,section_rows
# Independent expected piecewise axial-rise model written in interval form.
def axial(t):
 assert 0<=t<=6
 if t>3:return 35-axial(6-t)
 if t<=1:return 3.5*t
 if t<=1.5:
  u=(t-1)/.5;return 3.5+3.5*.5*u+4*.5*(u**3-u**4/2)
 return 6.25+7.5*(t-1.5)
def local_pitch(t):
 q=min(t,6-t)
 if q<=1:return 3.5
 if q>=1.5:return 7.5
 u=(q-1)/.5;return 3.5+4*u*u*(3-2*u)
def near(a,b,t=.003):return abs(a-b)<t

def check_model(path,real_section=True):
 assert sha(ROOT/'requirements.json')==REQHASH,'requirements changed'
 h=sha(path);solid=read(path);assert solid.isValid() and len(solid.Solids())==1,'one valid body'
 faces=solid.Faces();assert len(faces)==3 and sorted(f.geomType() for f in faces)==['BSPLINE','PLANE','PLANE'],'unsupported surface topology'
 b=solid.BoundingBox();bb=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax];end_proj=1.25*(2*math.pi*10)/math.hypot(2*math.pi*10,3.5)
 assert all(near(x,y) for x,y in zip(bb,[-11.25,11.25,-11.25,11.25,-end_proj,35+end_proj])),('envelope',bb)
 a=BRepAdaptor_Surface(next(f for f in faces if f.geomType()=='BSPLINE').wrapped)
 assert a.IsUPeriodic() and not a.IsVPeriodic(),'surface parameters'
 assert near(a.FirstUParameter(),0,1e-7) and near(a.LastUParameter(),2*math.pi,1e-7) and near(a.FirstVParameter(),0,1e-7) and near(a.LastVParameter(),6,1e-7),'surface turns/parameter domain'
 centers=[];max_center=max_radius=max_plane=max_tangent=0
 for k in range(97):
  t=k/16;ps=np.array([a.Value(2*math.pi*i/16,t).Coord() for i in range(16)]);c=ps.mean(0)
  ex=np.array([10*math.cos(2*math.pi*t),10*math.sin(2*math.pi*t),axial(t)])
  dev=float(np.linalg.norm(c-ex));assert dev<.003,('actual section center/hand/pitch',t,dev,c.tolist(),ex.tolist())
  rr=np.linalg.norm(ps-c,axis=1);rd=float(np.max(abs(rr-1.25)));assert rd<.003,('actual wire radius',t,rd)
  u=ps[0]-c;v=ps[4]-c;n=np.cross(u,v);n/=np.linalg.norm(n);plan=float(np.max(abs((ps-c)@n)));assert plan<1e-5,'wire section not planar'
  tang=np.array([-2*math.pi*10*math.sin(2*math.pi*t),2*math.pi*10*math.cos(2*math.pi*t),local_pitch(t)]);tang/=np.linalg.norm(tang);normal_err=1-abs(float(n@tang));assert normal_err<1e-6,'wire section not normal to centerline'
  max_center=max(max_center,dev);max_radius=max(max_radius,rd);max_plane=max(max_plane,plan);max_tangent=max(max_tangent,normal_err)
  centers.append({'turn':t,'center_mm':c.tolist(),'radius_mm':float(rr.mean()),'center_error_mm':dev,'radius_error_mm':rd})
 # Recover direction and full number of turns from sampled world-space centres, not V parameter alone.
 ang=np.unwrap(np.arctan2([c['center_mm'][1] for c in centers],[c['center_mm'][0] for c in centers]));turns=float((ang[-1]-ang[0])/(2*math.pi))
 assert near(turns,6,1e-5) and min(np.diff(ang))>0,'right hand / turns'
 # True swept-wire end caps must be planar circles in actual STEP, their centres and normals match endpoints.
 cap=[]
 for f in (f for f in faces if f.geomType()=='PLANE'):
  c=f.Center();assert near(f.Area(),math.pi*1.25**2,1e-5),'cap area';assert len(f.Edges())==1,'one end cap boundary';edge=f.Edges()[0];assert edge.IsClosed() and near(edge.Length(),2*math.pi*1.25,1e-5),'end cap boundary';assert all(near((edge.positionAt(k/32)-c).Length,1.25,1e-5) for k in range(32)),'actual cap radius';normal=f.normalAt();tan=cq.Vector(0,2*math.pi*10,3.5).normalized();assert abs(abs(normal.dot(tan))-1)<1e-7,'end cap tangent normal'
  cap.append([c.x,c.y,c.z])
 cap.sort(key=lambda c:c[2]);assert all(near(x,y) for q,p in zip(cap,[[10,0,0],[10,0,35]]) for x,y in zip(q,p)),('end cap centres',cap)
 # Analytic independent length integral; sweep is spline approximation, volume is a corroboration, not identity proof.
 nodes,weights=np.polynomial.legendre.leggauss(64);length=0
 for lo,hi in zip((0,1,1.5,4.5,5),(1,1.5,4.5,5,6)):
  tt=(hi+lo)/2+(hi-lo)/2*nodes;length+=(hi-lo)/2*sum(w*math.hypot(2*math.pi*10,local_pitch(float(t))) for w,t in zip(weights,tt))
 expected_volume=length*math.pi*1.25**2;measured=solid.Volume();assert near(measured,expected_volume,.05),('analytic volume envelope',measured,expected_volume)
 sections=[]
 if real_section:
  rows=section_rows(path);assert len(rows)==12,'12 actual full loops in plane x=0'
  for i,row in enumerate(rows):
   t=.25+.5*i;z,y=row['center'];bounds=row['bounds'];assert near(z,axial(t),.015) and near(y,10*math.sin(2*math.pi*t),.015),('actual radial section address',t,row['center']);assert near(bounds[3]-bounds[2],2.5,.015),'section radial width'
   assert 2.49<bounds[1]-bounds[0]<2.54,'oblique section axial width';sections.append({'turn':t,'center_mm':row['center'],'bounds_mm':bounds,'points':row['points']})
 assert sha(path)==h,'changed source'
 return solid,{'source_sha256':h,'bbox_mm':bb,'free_envelope_mm':bb[-1]-bb[-2],'turns_from_world_centers':turns,'direction':'right','end_caps_mm':cap,'surface_section_samples':len(centers),'surface_point_samples':len(centers)*16,'max_section_center_error_mm':max_center,'max_wire_radius_error_mm':max_radius,'max_section_planarity_error_mm':max_plane,'max_tangent_normal_error':max_tangent,'centerline_samples':centers,'actual_radial_section_loops':sections,'analytic_centerline_length_mm':length,'analytic_tube_volume_mm3':expected_volume,'step_nonadaptive_volume_mm3':measured,'volume_tolerance_mm3':.05,'manufacturing_release_allowed':False}
REQHASH='c74cdf1bff2514170f2555a728491cbbe385314de00680c1732d55ef7975d54a'
