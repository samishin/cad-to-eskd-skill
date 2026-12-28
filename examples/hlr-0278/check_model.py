"""Actual BRep normal-width, radius, gaps, tangents, and one isolated removed section."""
import math
import cadquery as cq
from geometry import read,views,closed_loops,R,V,frame,section_data
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
def check_model(path):
 s=read(path);b=s.BoundingBox()
 assert abs(b.zmin)<1e-6 and abs(b.zmax-8)<1e-6
 cs=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-8)<1e-7 and f.Area()>1000]
 assert len(cs)==1;f=cs[0];edges=f.Edges()
 assert len(edges)==8 and sum(e.geomType()=='BSPLINE' for e in edges)==2 and sum(e.geomType()=='LINE' for e in edges)==6
 c0,t0,n0=frame(0);c1,t1,n1=frame(math.radians(810))
 # Analytic strip length and exact topology (offset-area identity).
 a=12/(2*math.pi)
 fun=lambda r:(r*math.sqrt(r*r+a*a)+a*a*math.asinh(r/a))/(2*a)
 L=fun(51)-fun(24);v=(L+12+58)*2.4*8
 assert abs(s.Volume()-v)<.02,('analytical volume',s.Volume(),v)
 assert abs(f.Area()-v/8)<.003
 z=V(0,0,8)
 # Actual straight ends with correct location, length, normal and tangency at four joins.
 joins=[]
 for c,t,n,length,sign in [(c0,t0,n0,12,-1),(c1,t1,n1,58,1)]:
  for k in (-1,1):
   p=c+n*(1.2*k)+z;end=p+t*(sign*length)
   ls=[e for e in edges if e.geomType()=='LINE' and min((e.startPoint()-p).Length,(e.endPoint()-p).Length)<.001 and min((e.startPoint()-end).Length,(e.endPoint()-end).Length)<.001]
   assert len(ls)==1 and abs(ls[0].Length()-length)<1e-6
   bs=[e for e in edges if e.geomType()=='BSPLINE' and min((e.startPoint()-p).Length,(e.endPoint()-p).Length)<.001]
   assert len(bs)==1
   e=bs[0];tan=e.tangentAt(0 if (e.startPoint()-p).Length<.001 else 1);dot=abs(tan.dot(t))
   assert dot>1-1e-8,('tangent mismatch',dot)
   joins.append({'end':'inner' if sign==-1 else 'outer','length_mm':ls[0].Length(),'actual_join':p.toTuple(),'tangent_abs_dot':dot})
 # Actual line/face boolean common, not just generated control points.
 widths=[];errors=[];rerrors=[]
 def intervals(c,n,lo,hi):
  q=cq.Edge.makeLine(c+n*lo,c+n*hi).intersect(f)
  return sorted(tuple(sorted(((e.startPoint()-c).dot(n),(e.endPoint()-c).dot(n)))) for e in q.Edges())
 for i in range(406):
  theta=math.radians(2*i);c,t,n=frame(theta);q=intervals(c+z,n,-3,3)
  assert len(q)==1,('normal common',i,q)
  x,y=q[0];err=max(abs(x+1.2),abs(y-1.2))
  assert err<.008,('actual normal offsets',i,x,y)
  center=c+n*((x+y)/2);rerror=abs(math.hypot(center.x,center.y)-(24+2*i/30))
  assert rerror<.008
  widths.append(y-x);errors.append(err);rerrors.append(rerror)
 # Actual tangential ends normal widths at 5 equally spaced stations each (away from join/end).
 for c,t,n,L0,sign in [(c0,t0,n0,12,-1),(c1,t1,n1,58,1)]:
  for fraction in (.1,.25,.5,.75,.9):
   q=intervals(c+z+t*(sign*L0*fraction),n,-3,3)
   assert len(q)==1 and max(abs(q[0][0]+1.2),abs(q[0][1]-1.2))<1e-6
 # True adjacent-turn clearance along local transverse normals, not a global min claim.
 normal_gaps=[]
 for deg in range(5,445,5):
  c,t,n=frame(math.radians(deg));q=intervals(c+z,-n,0,16)
  assert len(q)==2 and abs(q[0][0])<1e-6 and abs(q[0][1]-1.2)<.008
  gap=q[1][0]-q[0][1]
  assert 9.45<gap<9.65,('normal gap',deg,q)
  normal_gaps.append(gap)
 # Independent radial crossing with actual solid classification and bisection.
 # Boolean edge/face Common on three azimuths omitted an outer intersection despite
 # verified normal sections, so this second method does not trust that omission.
 radial_gaps=[];cl=BRepClass3d_SolidClassifier(s.wrapped)
 def radial_inside(n,r):
  p=n*r+V(0,0,4);cl.Perform(gp_Pnt(*p.toTuple()),1e-7)
  return cl.State()!=TopAbs_OUT
 for deg in range(5,360,10):
  a0=math.radians(deg);n=V(math.cos(a0),math.sin(a0),0);matched=[]
  for theta in range(deg,811,360):
   radius=24+theta/30;assert radial_inside(n,radius)
   bounds=[]
   for sign in (-1,1):
    inside,outside=0.,3.;assert not radial_inside(n,radius+sign*outside)
    for k in range(22):
     mid=(inside+outside)/2
     if radial_inside(n,radius+sign*mid):inside=mid
     else:outside=mid
    bounds.append(radius+sign*(inside+outside)/2)
   assert abs(sum(bounds)/2-radius)<.015
   matched.append(bounds)
  for i in range(len(matched)-1):
   gap=matched[i+1][0]-matched[i][1]
   assert 9.56<gap<9.61;radial_gaps.append(gap)
 # Real single rectangular section, no clipping patch; plane crosses complete BRep.
 sec=section_data(s);loops=closed_loops(sec['section'])
 assert len(loops)==1 and len(sec['section'])==4 and len(loops[0])==5
 pts=loops[0][:-1]
 assert all(abs(abs(x)-1.2)<1e-6 and min(abs(y),abs(y-8))<1e-6 for x,y in pts)
 assert abs(sum(x*y1-x1*y for (x,y),(x1,y1) in zip(loops[0],loops[0][1:]))/2)>19.19999
 # Actual solid material probes across height and radial width, not only top face.
 cl=BRepClass3d_SolidClassifier(s.wrapped);count=0
 for deg in range(0,811,15):
  c,t,n=frame(math.radians(deg))
  if deg==0 or deg==810:continue
  for x in (-1.25,-1.15,0,1.15,1.25):
   for zz in (.05,4,7.95):
    p=c+n*x+V(0,0,zz);cl.Perform(gp_Pnt(*p.toTuple()),1e-7);assert cl.State() in (TopAbs_IN,TopAbs_OUT)
    assert (cl.State()==TopAbs_IN)==(abs(x)<1.2);count+=1
 return s,{'solid_count':1,'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'analytic_centerline_length_mm':L,'top_face_boundary_BSplines':2,'actual_normal_sections':len(widths),'actual_normal_width_range_mm':[min(widths),max(widths)],'actual_boundary_max_error_mm':max(errors),'actual_center_radius_max_error_mm':max(rerrors),'actual_end_section_stations':10,'actual_tangent_joins':joins,'actual_normal_gap_stations':len(normal_gaps),'actual_normal_gap_range_mm':[min(normal_gaps),max(normal_gaps)],'actual_radial_gap_stations':len(radial_gaps),'actual_radial_gap_range_mm':[min(radial_gaps),max(radial_gaps)],'actual_solid_classification_probes':count,'actual_isolated_section':sec,'manufacturing_release_allowed':False}
if __name__=='__main__':
 from geometry import ROOT
 print(check_model(ROOT/'SPURV-0278.step')[1])
