"""Independent imported-solid analytic annular-sector/torus/normal-gauge witness."""
import math,json
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read,cut,closed_loops
REQ='7ba27949e02c81b7451fc431deb9b7693f3de549f543b1f587e393a1b22d26e5'
def polar(r,a,z):
 a=math.radians(a);return (r*math.cos(a),r*math.sin(a),z)
def near(a,b,t=.0004):return abs(a-b)<t
def classify(c,p):
 c.Perform(gp_Pnt(*map(float,p)),1e-6);r=c.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);c=BRepClass3d_SolidClassifier(s.wrapped)
 a=4*math.pi;j=98/3
 b=(90**2-35**2);o=90*a+j+((95**2-93**2)/2)*11;i=35*a-j+((32**2-30**2)/2)*10
 ev=math.radians(110)*b+math.radians(30)*o+math.radians(28)*i
 assert near(s.Volume(),ev,.001),('analytic volume',s.Volume(),ev)
 bb=s.BoundingBox();assert near(bb.zmin,-13) and near(bb.zmax,16)
 tor=[];cyl=[]
 for f in s.Faces():
  if f.geomType()=='TORUS':
   t=BRepAdaptor_Surface(f.wrapped).Torus();p=t.Location();axis=t.Axis().Direction()
   assert near(p.X(),0) and near(p.Y(),0) and near(abs(axis.Z()),1)
   tor.append((round(t.MajorRadius(),7),round(t.MinorRadius(),7),round(p.Z(),7)))
  elif f.geomType()=='CYLINDER':
   t=BRepAdaptor_Surface(f.wrapped).Cylinder();p=t.Location();axis=t.Axis().Direction()
   assert near(p.X(),0) and near(p.Y(),0) and near(abs(axis.Z()),1)
   cyl.append((round(t.Radius(),7),round(f.BoundingBox().zmin,7),round(f.BoundingBox().zmax,7)))
 assert sorted(tor)==sorted([(90,3,5),(90,5,5),(35,3,-3),(35,5,-3)]),('true tori',tor)
 for x in [(93,5,16),(95,5,16),(30,-13,-3),(32,-13,-3)]:assert any(all(near(v,w) for v,w in zip(x,y)) for y in cyl),('true flange cylinders',x,cyl)
 count=0
 for theta in [-.5,.5,11.5,12.5,27,41.5,42.5,63.5,64.5,78,91.5,92.5,109.5,110.5]:
  for r in [34.5,35.5,55,89.5,90.5]:
   for z in [-.2,.2,1.8,2.2]:
    if r in [34.5,90.5] and 0<theta<110:continue
    expect=0<theta<110 and 35<r<90 and 0<z<2
    assert classify(c,polar(r,theta,z))==expect,('base polar material',r,theta,z);count+=1
 for side,angles,rc,zc,dr,dz,zplane in [('P1',[11.5,12.5,27,41.5,42.5,63.5,78,92.5],90,5,1,-1,10),('P2',[12.5,27,42.5,63.5,64.5,78,91.5,92.5],35,-3,-1,1,-8)]:
  for theta in angles:
   present=(12<theta<42) if side=='P1' else (64<theta<92)
   for alpha in [15,30,45,60,75]:
    ang=math.radians(alpha)
    for r in [2.98,3.02,4,4.98,5.02]:
     vr=rc+dr*r*math.sin(ang);vz=zc+dz*r*math.cos(ang)
     assert classify(c,polar(vr,theta,vz))==(present and 3<r<5),('normal gauge',side,theta,alpha,r);count+=1
   for r in ([92.98,93.02,94,94.98,95.02] if side=='P1' else [29.98,30.02,31,31.98,32.02]):
    expect=present and ((93<r<95) if side=='P1' else (30<r<32))
    assert classify(c,polar(r,theta,zplane))==expect,('flange end angle',side,theta,r);count+=1
 cuts=[]
 for ang,ov,iv,area0 in [(27,15,28,110+a+22),(78,0,14,110+a+20)]:
  g=cut(s,ang);lp=closed_loops(g['section']);assert len(lp)==1
  exp=math.radians(110-ang)*b+math.radians(ov)*o+math.radians(iv)*i;actual=area(lp[0])
  assert near(g['remaining_volume_mm3'],exp,.001) and near(actual,area0,.03),('section volume/area',ang,g['remaining_volume_mm3'],exp,actual,area0)
  cuts.append({'azimuth_deg':ang,'actual_halfspace_mm3':g['remaining_volume_mm3'],'analytic_halfspace_mm3':exp,'actual_section_area_mm2':actual,'analytic_section_area_mm2':area0})
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'analytic_volume_mm3':ev,'true_tori':tor,'true_cylinders':cyl,'material_normal_gauge_samples':count,'actual_cuts':cuts,'manufacturing_release_allowed':False}
