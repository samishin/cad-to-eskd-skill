"""Independent imported-solid volume/void separation, actual flats/bores/cones, two real cuts."""
import math,json,itertools
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,cut,closed_loops,ANGLE,blank
REQ='0d61d57070f28f389e868806929b3bda650c62cadbbc36a53f4a0dd6493158c6'
def near(a,b,t=.0004):return abs(a-b)<t
def classify(c,p):
 c.Perform(gp_Pnt(*map(float,p)),1e-6);r=c.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);c=BRepClass3d_SolidClassifier(s.wrapped)
 bv=math.pi*(36**2*12+29**2*7)+math.sqrt(3)/2*44**2*17
 av=math.pi*(11**2*36+2*34/3);v1=math.pi*3**2*7;v2=math.pi*(6**2*3+4**2*6)
 ev=bv-av-v1-v2
 assert near(s.Volume(),ev,.001),('analytic volume',s.Volume(),ev)
 bb=s.BoundingBox();assert all(near(x,y) for x,y in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-36,36,-36,36,0,36)))
 # Independent geometry for void partition, not a reconstruction from source generator.
 b=cq.Solid.makeCylinder(36,12).fuse(cq.Solid.makeCylinder(29,7,cq.Vector(0,0,12)))
 rr=44/math.sqrt(3);vertices=[(rr*math.cos(math.radians(30+60*i)),rr*math.sin(math.radians(30+60*i))) for i in range(6)]
 b=b.fuse(cq.Workplane('XY').workplane(offset=19).polyline(vertices).close().extrude(17).val()).clean()
 vs=b.cut(s).Solids();assert len(vs)==3,('three disconnected actual voids',len(vs))
 act=sorted(x.Volume() for x in vs);exp=sorted((av,v1,v2));assert all(near(x,y,.001) for x,y in zip(act,exp))
 cyl=[];cone=[];hexfaces=[]
 for f in s.Faces():
  g=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   t=g.Cylinder();p=t.Location();axis=t.Axis().Direction();assert near(abs(axis.Z()),1)
   cyl.append((round(t.Radius(),7),round(p.X(),7),round(p.Y(),7),round(bb.zmin,7),round(bb.zmax,7)))
  elif f.geomType()=='CONE':
   t=g.Cone();p=t.Location();axis=t.Axis().Direction();assert near(abs(axis.Z()),1) and near(p.X(),0) and near(p.Y(),0)
   cone.append((round(abs(math.degrees(t.SemiAngle())),6),round(bb.zmin,7),round(bb.zmax,7)))
  elif f.geomType()=='PLANE' and near(bb.zmin,19) and near(bb.zmax,36):
   n=f.normalAt();p=f.Center();assert near(n.z,0) and near(n.dot(p),22)
   th=round(math.degrees(math.atan2(n.y,n.x))%360,5)%360;hexfaces.append(th)
  else:assert f.geomType()=='PLANE'
 exp_cyl=[(36,0,0,0,12),(29,0,0,12,19),(11,0,0,1,35),(3,24,0,0,7),(4,-15,20,3,9),(6,-15,20,0,3)]
 assert sorted(cyl)==sorted(exp_cyl),('true cylinders',cyl)
 assert sorted(cone)==[(45,0,1),(45,35,36)],('two actual chamfers',cone)
 assert sorted(hexfaces)==[0,60,120,180,240,300],('true six flats',hexfaces)
 count=0
 for cx,cy,r,zmax,cb in [(24,0,3,7,None),(-15,20,4,9,6)]:
  for z in (.2,2.8,3.2,6.8,7.2,8.8,9.2,11.8):
   for t in (0,45,90,135,180,225,270,315):
    a=math.radians(t)
    for rad in (r-.1,r+.1,(cb-.1 if cb else r+.2),(cb+.1 if cb else r+.3)):
     expected=not (z<zmax and rad<(cb if cb and z<3 else r))
     assert classify(c,(cx+rad*math.cos(a),cy+rad*math.sin(a),z))==expected,('hole depth/radius/material',cx,cy,z,rad);count+=1
 # Independence from axial bore and exterior verified by volume + actual material at radial bridge.
 for z in (.2,3.2,6.8,8.8,11.8):
  for x,y in [(15,0),(-9,12),(32,0),(-21,28)]:
   assert classify(c,(x,y,z)),('separating material',x,y,z);count+=1
 cuts=[]
 for ang,remaining,removed_area in [(0,(bv-av)/2-v1/2-v2,6*7),(ANGLE,(bv-av)/2-v2/2,12*3+8*6)]:
  g=cut(s,ang);lp=closed_loops(g['section']);assert len(lp)==2,('separate section loops',ang,len(lp))
  delta=min(abs((ang-k+180)%360-180) for k in (0,60,120,180,240,300))
  hexwidth=44/math.cos(math.radians(delta));expected_area=72*12+58*7+hexwidth*17-(22*36+2)-removed_area
  aa=sum(area(l) for l in lp)
  assert near(g['remaining_volume_mm3'],remaining,.001) and near(aa,expected_area,.03),('actual halfspace and cut area',ang,g['remaining_volume_mm3'],remaining,aa,expected_area)
  cuts.append({'azimuth_deg':ang,'actual_halfspace_mm3':g['remaining_volume_mm3'],'analytic_halfspace_mm3':remaining,'actual_section_area_mm2':aa,'analytic_section_area_mm2':expected_area,'section_loops':len(lp)})
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':ev,'actual_disconnected_voids_mm3':act,'analytic_disconnected_voids_mm3':exp,'true_cylinders':cyl,'true_chamfers':cone,'hex_flat_normals_deg':hexfaces,'actual_independent_material_probes':count,'actual_cuts':cuts,'thread_representation':'conditional only; no helical flank or manufacturing bore claim','manufacturing_release_allowed':False}
