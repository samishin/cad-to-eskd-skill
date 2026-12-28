"""Independent imported STEP face, ellipse and address evidence."""
import math,numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import ROOT,sha,read,cq,V,closed_loops
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b,t=.00003):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
REQHASH="619477f6014e964899ccfae16e2cecf3e514f6803353c5b9dcb074ae71a4fac5"
def check_model(path,requirements=ROOT/'requirements.json'):
 assert sha(requirements)==REQHASH,'requirements authority'
 h=sha(path);s=read(path);assert s.isValid() and len(s.Solids())==1,'one valid body'
 faces=s.Faces();assert sorted(f.geomType() for f in faces)==['CYLINDER']*4+['EXTRUSION']+['PLANE']*10,'face families'
 cyl=[];plane=[]
 for f in faces:
  a=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox();bb=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax]
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cyl.append((float(c.Radius()),bb,c.Axis().Direction().Coord(),c.Location().Coord()))
  elif f.geomType()=='PLANE':plane.append((bb,float(f.Area())))
  else:e=a;eb=bb
 for r,x0,x1 in [(20,0,22),(27,22,72),(22,72,100),(12,0,12)]:
  assert sum(near(rr,r) and eq(bb[:2],[x0,x1]) and abs(abs(ax[0])-1)<1e-8 and abs(c[1])<1e-7 and abs(c[2])<1e-7 for rr,bb,ax,c in cyl)==1,('true cylinder',r,x0,x1)
 assert eq(eb,[12,100,-5,11,-7,3],.0001),'ellipse surface bounds'
 assert abs(abs(e.Direction().Coord()[0])-1)<1e-8 and 'Ellipse' in str(e.BasisCurve().GetType()),'true ellipse extrusion'
 ell=e.BasisCurve().Ellipse();cen=ell.Location().Coord();xd=ell.XAxis().Direction().Coord()
 assert near(ell.MajorRadius(),8) and near(ell.MinorRadius(),5) and near(cen[1],3) and near(cen[2],-2) and abs(abs(xd[1])-1)<1e-7,'true ellipse axes/center/orientation'
 es=[];err=0
 for v in np.linspace(e.FirstVParameter(),e.LastVParameter(),5):
  for u in np.linspace(e.FirstUParameter(),e.LastUParameter(),145):
   x,y,z=e.Value(float(u),float(v)).Coord();d=abs(((y-3)/8)**2+((z+2)/5)**2-1);err=max(err,d);assert d<1e-8 and 11.99999<=x<=100.00001
   es.append([x,y,z])
 assert len(es)==725
 # Slot faces, independent floor, two side faces and two end faces.
 for bb,area in [([37,61,-4,4,23,23],192),([37,61,-4,-4,23,math.sqrt(27**2-4**2)],24*(math.sqrt(27**2-4**2)-23)),([37,61,4,4,23,math.sqrt(27**2-4**2)],24*(math.sqrt(27**2-4**2)-23))]:
  assert any(eq(bb,q) and near(area,a,.00005) for q,a in plane),('slot actual planar address',bb)
 edge_area=4*math.sqrt(27**2-4**2)+27**2*math.asin(4/27)-8*23
 for x in (37,61):
  assert any(eq([x,x,-4,4,23,27],q) and near(edge_area,a,.00005) for q,a in plane),'slot end face'
 v=math.pi*(20**2*22+27**2*50+22**2*28-12**2*12-8*5*88)-edge_area*24
 assert near(s.Volume(),v,.03),('analytic volume',s.Volume(),v)
 probes=[]
 for x in (1,6,11):probes.extend((x,y,z,k) for y,z,k in [(0,0,False),(11,0,False),(0,11,False),(13,0,True),(-13,0,True)])
 for x in (13,24,49,71,99):probes.extend((x,y,z,k) for y,z,k in [(3,-2,False),(10.9,-2,False),(-4.9,-2,False),(11.1,-2,True),(-5.1,-2,True),(3,2.9,False),(3,3.1,True),(3,-6.9,False),(3,-7.1,True)])
 for x in (38,49,60):probes.extend((x,y,z,k) for y,z,k in [(0,23.1,False),(0,22.9,True),(3.9,24,False),(4.1,24,True),(-4.1,24,True),(0,15,True)])
 for x in (36.9,61.1):probes.append((x,0,24,True))
 assert all(s.isInside(V(x,y,z),1e-7)==k for x,y,z,k in probes),'local material/void addresses'
 assert sha(path)==h
 return s,{'step_sha256':h,'faces':len(faces),'cylinders':len(cyl),'planes':len(plane),'genuine_extruded_ellipse':True,'ellipse_surface_samples':len(es),'max_ellipse_equation_residual':err,'slot_floor_z':23,'analytic_volume_mm3':v,'step_volume_mm3':s.Volume(),'local_probes':len(probes),'manufacturing_release_allowed':False}
