"""Actual quarter-turn connector surfaces, and actual local seam angle evidence."""
import math,json
import cadquery as cq
from geometry import ROOT,sha,read,V,normal_section,closed_loops
from check_model import sdf,area,expected_area
def audit(step):
 s=read(step);fs=s.Faces();cyl=[];tor=[]
 for f in fs:
  if f.geomType()=='TORUS':
   a=f._geomAdaptor().Torus();p=a.Location();d=a.Axis().Direction()
   assert abs(p.X()-55)<1e-5 and abs(p.Y()-35)<1e-5 and abs(abs(d.Z())-1)<1e-7
   tor.append((a.MajorRadius(),a.MinorRadius(),p.Z()))
  elif f.geomType()=='CYLINDER':
   a=f._geomAdaptor().Cylinder();p=a.Location();d=a.Axis().Direction()
   if abs(d.Z())>.99:
    assert abs(p.X()-55)<1e-5 and abs(p.Y()-35)<1e-5
    b=f.BoundingBox();cyl.append((a.Radius(),b.xmin,b.xmax,b.ymin,b.ymax))
 assert sorted(round(x[0],6) for x in cyl)==[23,25,45,47]
 assert sorted((round(x,6),round(y,6),round(z,6)) for x,y,z in tor)==sorted((x,y,z) for x in (28,42) for y in (3,5) for z in (-4,4))
 q=math.sqrt(.5);C=V(55+35*q,35-35*q,0);n=V(q,q,0);u=V(q,-q,0)
 g=normal_section(s,C,n,u);ls=sorted(closed_loops(g['section']),key=area,reverse=True)
 for l,sh in zip(ls,[[24,18,5],[20,14,3]]):assert max(abs(sdf(p,sh)) for p in l)<.0004 and abs(area(l)-expected_area(sh))<.03
 # Actual adjacent imported faces across transition endpoints: report angles,
 # not a false G1 surface continuity claim. Centerline tangency is geometric.
 seam=[]
 for i,f in enumerate(fs):
  if f.geomType()!='BSPLINE':continue
  for e in f.Edges():
   b=e.BoundingBox();st=None
   if abs(b.xmin-b.xmax)<1e-5 and min(abs(b.xmin-x) for x in (20,55))<1e-5:st='X'+str(round(b.xmin))
   if abs(b.ymin-b.ymax)<1e-5 and min(abs(b.ymin-y) for y in (50,85))<1e-5:st='Y'+str(round(b.ymin))
   if st is None or e.Length()<.01:continue
   other=[g for g in fs if g.geomType()!='BSPLINE' and any(x.isSame(e) for x in g.Edges())]
   if len(other)!=1:continue
   p=e.positionAt(.5);a=f.normalAt(p);b=other[0].normalAt(p)
   ang=math.degrees(math.acos(max(-1,min(1,a.dot(b)))))
   seam.append({'station':st,'midpoint_mm':p.toTuple(),'angle_between_actual_normals_deg':ang})
 assert len(seam)>=8
 return {'step_sha256':sha(step),'actual_elbow_cylinders':cyl,'actual_elbow_tori':tor,'actual_midbend_center':C.toTuple(),'actual_midbend_normal':n.toTuple(),'actual_normal_section_areas':[area(l) for l in ls],'actual_seam_normal_angles':seam,'surface_tangency_claim':False,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0307.step');(ROOT/'elbow-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',len(r['actual_seam_normal_angles']), min(q['angle_between_actual_normals_deg'] for q in r['actual_seam_normal_angles']),max(q['angle_between_actual_normals_deg'] for q in r['actual_seam_normal_angles']))
