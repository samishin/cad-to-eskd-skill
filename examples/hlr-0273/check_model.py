import math
import cadquery as cq
from geometry import read,views,closed_loops,R,V,floor,slope
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
def check_model(path):
 s=read(path);b=s.BoundingBox()
 assert all(abs(a-e)<1e-5 for a,e in zip([b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax],[0,80,0,64,0,60]))
 c=BRepClass3d_SolidClassifier(s.wrapped)
 def inside(x,y,z):
  c.Perform(gp_Pnt(x,y,z),1e-6);assert c.State() in (TopAbs_IN,TopAbs_OUT);return c.State()==TopAbs_IN
 def classify(x,y,z):
  r=math.hypot(x-40,y-32)
  return not ((r<25 and z>54) or (r<20 and z>floor(x,37,12)) or (r<22 and z<5) or (r<17 and z<floor(x,22,6)))
 n=0
 for x in [2,14.7,15.3,18.3,19.7,20.3,22.7,23.3,28,34,40,46,52,56.7,57.3,59.7,60.3,64.7,65.3,78]:
  for y in [2,6.7,7.3,9.7,10.3,14.7,15.3,19.7,24,32,40,44.3,48.7,49.3,53.7,54.3,56.7,57.3,62]:
   r=math.hypot(x-40,y-32)
   if min(abs(r-a) for a in [17,20,22,25])<.025:continue
   for z in [0.2,4.9,5.1,10,16,21,24,30,35,39,45,53.9,54.1,59.8]:
    if min(abs(z-floor(x,zz,t)) for zz,t in [(37,12),(22,6)])<.025:continue
    assert inside(x,y,z)==classify(x,y,z),('classification',x,y,z);n+=1
 # Planar surfaces identified by actual center and nonzero slope. Analytic ellipse boundaries.
 ell=[]
 for f in s.Faces():
  if f.geomType()!='PLANE':continue
  edges=[e for e in f.Edges() if e.geomType()=='ELLIPSE']
  if not edges:continue
  assert len(edges)==1 and len(f.Edges())==1
  e=edges[0];cc=BRepAdaptor_Curve(e.wrapped).Ellipse();xyz=f.Center().toTuple();z=xyz[2]
  top=z>30;a=12 if top else 6;r=20 if top else 17;zz=37 if top else 22
  assert abs(cc.MajorRadius()-r/math.cos(math.radians(a)))<1e-6 and abs(cc.MinorRadius()-r)<1e-6
  assert math.dist((cc.Location().X(),cc.Location().Y(),cc.Location().Z()),(40,32,zz))<1e-6
  assert abs(f.Area()-math.pi*r*r/math.cos(math.radians(a)))<1e-5
  for i in range(120):
   p=e.positionAt(i/120);assert abs(math.hypot(p.x-40,p.y-32)-r)<1e-5 and abs(p.z-floor(p.x,zz,a))<1e-5
   n+=1
  ell.append({'address':'К1' if top else 'К2','actual_major_radius':cc.MajorRadius(),'actual_minor_radius':cc.MinorRadius(),'actual_center':xyz,'actual_area':f.Area(),'boundary_samples':120})
 assert len(ell)==2
 # Opposite cavity complements must be two separate BRep solids, independent analytic volumes.
 comp=cq.Solid.makeBox(80,64,60).cut(s).clean();sol=comp.Solids()
 ex=[math.pi*(22**2*5+17**2*(22-5)),math.pi*(25**2*6+20**2*(54-37))]
 assert len(sol)==2 and all(abs(x-y)<1e-4 for x,y in zip(sorted(q.Volume() for q in sol),sorted(ex)))
 assert abs(s.Volume()-(80*64*60-sum(ex)))<1e-4
 # Normal thickness via true material classification along lower-plane unit normal;
 # shared web is wedge, not constant-thickness or assumed offset.
 beta=slope(6);alpha=slope(12);norm=math.sqrt(1+beta**2);nx=-beta/norm;nz=1/norm
 thickness=[]
 for x in range(25,56,3):
  for y in range(17,48,3):
   if math.hypot(x-40,y-32)>=16.5:continue
   z=floor(x,22,6);dist=(floor(x,37,12)-z)/(nz-alpha*nx)
   xx=x+dist*nx;zz=z+dist*nz;assert abs(zz-floor(xx,37,12))<1e-9 and math.hypot(xx-40,y-32)<20
   for t,e in [(-.03,False),(.03,True),(dist/2,True),(dist-.03,True),(dist+.03,False)]:
    assert inside(x+t*nx,y,z+t*nz)==e,('normal thickness ray',x,y,t);n+=1
   thickness.append(dist)
 assert len(thickness)>50 and max(thickness)-min(thickness)>2
 g=views(s);loops=[closed_loops(q['section']) for q in g[2:]]
 assert all(len(q)==1 for q in loops)
 assert abs(g[3]['remaining_volume_mm3']-s.Volume()/2)>1 # asymmetry along X
 assert abs(g[2]['remaining_volume_mm3']-s.Volume()/2)<1e-4
 return s,{'solid_count':1,'volume_mm3':s.Volume(),'actual_distinct_complement_volumes_mm3':sorted(q.Volume() for q in sol),'actual_classification_and_ellipse_probes':n,'actual_ellipses':ell,'normal_rays':len(thickness),'normal_grid_thickness_min_max_mm':[min(thickness),max(thickness)],'vertical_extrema_at_common_chord_boundary_mm':[floor(x,37,12)-floor(x,22,6) for x in (23,57)],'full_section_loops':[len(q) for q in loops],'remaining_volumes_mm3':[q['remaining_volume_mm3'] for q in g[2:]]}
if __name__=='__main__':
 from geometry import ROOT
 print(check_model(ROOT/'SPURV-0273.step')[1])
