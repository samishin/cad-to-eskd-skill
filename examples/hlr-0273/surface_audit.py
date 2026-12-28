"""Actual analytic coaxial cylinder and step-plane inventory, not inferred from bbox."""
import math,json
from geometry import ROOT,read,sha,floor
from OCP.BRepAdaptor import BRepAdaptor_Surface
STEP=ROOT/'SPURV-0273.step'
def check_surfaces(path):
 s=read(path);cyl=[];rings=[]
 for f in s.Faces():
  if f.geomType()=='CYLINDER':
   a=BRepAdaptor_Surface(f.wrapped).Cylinder();axis=a.Axis();p=axis.Location();d=axis.Direction();b=f.BoundingBox()
   assert abs(p.X()-40)<1e-6 and abs(p.Y()-32)<1e-6 and abs(abs(d.Z())-1)<1e-6
   cyl.append([a.Radius(),b.zmin,b.zmax])
  elif f.geomType()=='PLANE' and len(f.Edges())==2 and all(e.geomType()=='CIRCLE' for e in f.Edges()):
   z=f.Center().z;rings.append([z,f.Area()])
 ex=[[17,5,floor(57,22,6)],[20,floor(20,37,12),54],[22,0,5],[25,54,60]]
 assert len(cyl)==4
 for obs,e in zip(sorted(cyl),ex):assert all(abs(a-b)<1e-5 for a,b in zip(obs,e)),(obs,e)
 assert len(rings)==2
 for obs,e in zip(sorted(rings),[[5,math.pi*(22**2-17**2)],[54,math.pi*(25**2-20**2)]]):assert all(abs(a-b)<1e-5 for a,b in zip(obs,e))
 return {'coaxial_actual_cylinders_radius_zmin_zmax':sorted(cyl),'actual_step_ring_z_area':sorted(rings)}
if __name__=='__main__':
 p={'step_sha256':sha(STEP),**check_surfaces(STEP)}
 (ROOT/'surface-audit.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n');print(p)
