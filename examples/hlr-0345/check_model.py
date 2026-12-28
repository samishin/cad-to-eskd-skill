"""Independent imported-solid void topology, true bottoms, boundary and section geometry probes."""
import math,json,itertools
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,closed_loops
from section_geometry import cut_projection
REQ='a19da45c433978b5c5c681958138a993c9a3ab96aa0c6002940c1ee946c01fea'
def near(a,b,t=.0004):return abs(a-b)<t
def classify(c,p):
 c.Perform(gp_Pnt(*map(float,p)),1e-6);r=c.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def expected_volumes():
 # Actual union of open rectangular pocket & cylinder; integrated circular chord.
 overlap=4*8+4*math.sqrt(48)+64*math.asin(.5)
 extra=28*8-overlap
 return math.pi*64*12+5*extra,math.pi*64*(10+8/3),math.pi*64*12+2*math.pi*8**3/3,extra
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);c=BRepClass3d_SolidClassifier(s.wrapped)
 v1,v2,v3,extra=expected_volumes();ev=120*80*32-v1-v2-v3
 assert near(s.Volume(),ev,.001),('analytic volume',s.Volume(),ev)
 bb=s.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,32)))
 vs=cq.Solid.makeBox(120,80,32).cut(s).Solids();assert len(vs)==3,('three disconnected actual voids',len(vs))
 act=sorted(x.Volume() for x in vs);exp=sorted((v1,v2,v3));assert all(near(x,y,.001) for x,y in zip(act,exp))
 cyl=[];cone=[];sphere=[];flat=[]
 for f in s.Faces():
  g=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   t=g.Cylinder();p=t.Location();axis=t.Axis().Direction();assert near(abs(axis.Z()),1)
   cyl.append((round(t.Radius(),7),round(p.X(),7),round(p.Y(),7),round(bb.zmin,7),round(bb.zmax,7)))
  elif f.geomType()=='CONE':
   t=g.Cone();p=t.Location();axis=t.Axis().Direction();assert near(abs(axis.Z()),1)
   cone.append((round(abs(math.degrees(t.SemiAngle())),6),round(p.X(),7),round(p.Y(),7),round(bb.zmin,7),round(bb.zmax,7)))
  elif f.geomType()=='SPHERE':
   t=g.Sphere();p=t.Location();sphere.append((round(t.Radius(),7),round(p.X(),7),round(p.Y(),7),round(p.Z(),7),round(bb.zmin,7),round(bb.zmax,7)))
  elif f.geomType()=='PLANE' and near(bb.zmin,20) and near(bb.zmax,20):
   p=f.Center();flat.append((round(p.x,7),round(p.y,7),f.Area()))
  else:assert f.geomType()=='PLANE'
 assert sorted(cyl)==sorted([(8,24,24,20,32),(8,65,40,22,32),(8,96,60,20,32)]),('three actual same-diameter cylinders',cyl)
 assert cone==[(45,65,40,14,22)],('true cone bottom',cone)
 assert sphere==[(8,96,60,20,12,20)],('true hemisphere bottom',sphere)
 assert len(flat)==1 and near(flat[0][0],24) and near(flat[0][1],24) and near(flat[0][2],math.pi*64,.001),('true flat floor',flat)
 n=0
 # Both sides of real analytic surfaces incl meridian normal gauge of sphere and cone.
 for cx,cy,z0,kind in [(24,24,20,'flat'),(65,40,22,'cone'),(96,60,20,'sphere')]:
  for z in (z0+.2,z0+4,31.8):
   for t in (0,45,90,135,180,225,270,315):
    a=math.radians(t)
    for r in (7.9,8.1):
     p=(cx+r*math.cos(a),cy+r*math.sin(a),z)
     void=r<8 or kind=='flat' and p[0]<28 and 20<p[1]<28 and z>27
     assert classify(c,p)==(not void),('cylinder address',kind,p);n+=1
  if kind=='flat':
   for rr in (0,2,4,7):
    for t in (0,45,90,135,180,225,270,315):
     a=math.radians(t)
     for z in (19.9,20.1):
      assert classify(c,(cx+rr*math.cos(a),cy+rr*math.sin(a),z))==(z<20);n+=1
  elif kind=='cone':
   for zl in (1,2,4,6,7):
    for a0 in (0,45,90,135,180,225,270,315):
     a=math.radians(a0)
     # outward cone normal (radial+ and axial−) on the true 45-degree surface.
     for off in (-.1,.1):
      rr=zl+off/math.sqrt(2);z=14+zl-off/math.sqrt(2)
      assert classify(c,(cx+rr*math.cos(a),cy+rr*math.sin(a),z))==(off>0),('cone true normal',a0,zl,off);n+=1
  else:
   for phi0 in (15,30,45,60,75):
    phi=math.radians(phi0)
    for a0 in (0,45,90,135,180,225,270,315):
     a=math.radians(a0)
     for r in (7.9,8.1):
      p=(cx+r*math.sin(phi)*math.cos(a),cy+r*math.sin(phi)*math.sin(a),20-r*math.cos(phi))
      assert classify(c,p)==(r>8),('sphere true normal',phi0,a0,r);n+=1
 # Real connected pocket open to left face through the upper interval only.
 for x in (.1,4,8,12,15,16.5,20,24,27):
  for y in (20.1,22,24,26,27.9):
   for z in (26.9,27.1,31.8):
    void=(x-24)**2+(y-24)**2<64 or z>27
    assert classify(c,(x,y,z))==(not void),('actual pocket connection',x,y,z);n+=1
 for x,y in ((8,19.9),(8,28.1),(8,30),(40,24),(49,40),(80,50)):
  assert classify(c,(x,y,29));n+=1
 cuts=[]
 for coord,v,removed in [(24,(120*(80-24)*32-v1/2-v2-v3),16*12+16*5),(40,(120*(80-40)*32-v2/2-v3),16*10+16*8/2),(60,(120*(80-60)*32-v3/2),16*12+math.pi*64/2)]:
  g=cut_projection(s,1,coord,-1,(1,0,0));lp=closed_loops(g['section']);assert len(lp)==1
  expa=120*32-removed;aa=area(lp[0])
  assert near(g['remaining_volume_mm3'],v,.001) and near(aa,expa,.03),('actual halfspace/section',coord,g['remaining_volume_mm3'],v,aa,expa)
  cuts.append({'coordinate_mm':coord,'actual_halfspace_mm3':g['remaining_volume_mm3'],'analytic_halfspace_mm3':v,'actual_section_area_mm2':aa,'analytic_section_area_mm2':expa})
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':ev,'actual_disconnected_voids_mm3':act,'analytic_disconnected_voids_mm3':exp,'pocket_extra_plan_area_mm2':extra,'true_cylinders':cyl,'true_cone':cone,'true_sphere':sphere,'true_flat_bottom':flat,'actual_independent_material_probes':n,'actual_cuts':cuts,'manufacturing_release_allowed':False}
