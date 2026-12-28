"""Independent imported-solid conical wall, finite flat, eccentric blind wall/floor and full cuts."""
import math,hashlib
from pathlib import Path
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,read,closed_loops,views
REQ='58e757d285a6a2c7361a76ca4cf43e0b5623b88d46ca685082962d0b50f44d73'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.0004):return abs(a-b)<t
def classify(c,p):
 c.Perform(gp_Pnt(*map(float,p)),1e-6);r=c.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p);return r==TopAbs_IN
def outer_rad(z):return 18 if z<12 else 14-(z-12)/8 if z<52 else 9
def mat(p):
 x,y,z=p
 return 0<z<76 and x*x+y*y<outer_rad(z)**2 and not (2<z<10 and y<-14 or z>60 and (x-2)**2+y*y<12.25)
def points():
 ps=[]
 for z in (.1,1.9,2.1,5,9.9,10.1,11.9,12.1,20,32,44,51.9,52.1,59.9,60.1,68,75.9):
  r=outer_rad(z)
  for a in range(0,360,15):
   t=math.radians(a)
   for dr in (-.11,.11):ps.append(((r+dr)*math.cos(t),(r+dr)*math.sin(t),z))
 for x in (-10,-7,-3,0,3,7,10):
  for y in (-14.1,-13.9):
   for z in (2.1,5,9.9):ps.append((x,y,z))
  for z in (1.9,2.1,9.9,10.1):ps.append((x,-14.5,z))
 for z in (60.1,65,72,75.9):
  for a in range(0,360,22):
   t=math.radians(a)
   for dr in (-.11,.11):ps.append((2+(3.5+dr)*math.cos(t),(3.5+dr)*math.sin(t),z))
 for z in (59.9,60.1):
  for a in range(0,360,30):
   t=math.radians(a);ps.append((2+2.6*math.cos(t),2.6*math.sin(t),z))
 return ps
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ,'authority bytes'
 s=read(path);cap=324*math.acos(14/18)-14*math.sqrt(128);base=math.pi*(324*12+40/3*403+81*24);blind=math.pi*12.25*16;ev=base-8*cap-blind
 assert near(s.Volume(),ev,.001),('analytic volume',s.Volume(),ev)
 bb=s.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-18,18,-18,18,0,76)))
 cyl=[];cone=[];flat=[];floor=[]
 for f in s.Faces():
  g=BRepAdaptor_Surface(f.wrapped);b=f.BoundingBox()
  if f.geomType()=='CONE':
   q=g.Cone();d=q.Axis().Direction().Coord();loc=q.Location().Coord()
   assert near(abs(d[2]),1) and near(loc[0],0) and near(loc[1],0) and near(abs(math.tan(q.SemiAngle())),1/8)
   assert near(b.zmin,12) and near(b.zmax,52) and near(q.RefRadius(),14)
   ar=math.pi*(14+9)*math.sqrt(40**2+5**2);assert near(f.Area(),ar,.001)
   cone.append({'axis':d,'location':loc,'semi_angle_deg':abs(math.degrees(q.SemiAngle())),'z_span_mm':[b.zmin,b.zmax],'actual_area_mm2':f.Area()})
  elif f.geomType()=='CYLINDER':
   q=g.Cylinder();c=q.Location().Coord();d=q.Axis().Direction().Coord();assert near(abs(d[2]),1)
   cyl.append((round(q.Radius(),6),round(c[0],6),round(c[1],6),round(b.zmin,6),round(b.zmax,6)))
  elif f.geomType()=='PLANE':
   q=g.Plane();n=q.Axis().Direction().Coord();p=q.Location().Coord()
   if near(abs(n[1]),1):
    assert near(p[1],-14) and near(b.zmin,2) and near(b.zmax,10) and near(f.Area(),16*math.sqrt(128),.001),('actual finite flat',p,n,f.Area())
    flat.append({'actual_plane_y_mm':p[1],'axial_interval_mm':[b.zmin,b.zmax],'actual_area_mm2':f.Area(),'normal':n})
   if near(b.zmin,60) and near(b.zmax,60):
    c=f.Center();assert near(c.x,2) and near(c.y,0) and near(f.Area(),math.pi*12.25,.001)
    floor.append({'center_mm':c.toTuple(),'area_mm2':f.Area()})
  else:raise AssertionError(('unexpected surface',f.geomType()))
 assert sorted(cyl)==sorted([(18,0,0,0,12),(9,0,0,52,76),(3.5,2,0,60,76)]),('actual cylinders/axis addresses',cyl)
 assert len(cone)==len(flat)==len(floor)==1
 c=BRepClass3d_SolidClassifier(s.wrapped);ps=points()
 for p in ps:assert classify(c,p)==mat(p),('actual material/void witness',p)
 # Normal probes on actual frustum, rather than only fixed-z radii.
 n=0
 for z in (13,19,29,39,49,51):
  r=outer_rad(z)
  for a in range(0,360,30):
   t=math.radians(a)
   for off in (-.1,.1):
    rr=r+off/math.sqrt(1+(1/8)**2);zz=z+off/8/math.sqrt(1+(1/8)**2)
    assert classify(c,(rr*math.cos(t),rr*math.sin(t),zz))==(off<0);n+=1
 gs=views(s);capb=12.25*math.acos(2/3.5)-2*math.sqrt(8.25)
 expected={'A':(1672,(base-blind)/2),'B':(400+920+432-32*math.sqrt(8.25),base/2-4*cap-16*capb)}
 sec=[]
 for k,(ar,vol) in expected.items():
  g=gs[k];l=closed_loops(g['section']);assert len(l)==1
  aa=area(l[0]);assert near(aa,ar,.01) and near(g['remaining_volume_mm3'],vol,.001),('actual cut',k,aa,ar,g['remaining_volume_mm3'],vol)
  sec.append({'section':k,'actual_area_mm2':aa,'analytic_area_mm2':ar,'actual_halfspace_mm3':g['remaining_volume_mm3'],'analytic_halfspace_mm3':vol,'closed_loops':1})
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':ev,'true_cone':cone,'actual_cylinders':cyl,'finite_flat':flat,'hole_floor':floor,'actual_material_probes':len(ps),'normal_cone_probes':n,'sections':sec,'manufacturing_release_allowed':False}
