"""Actual six cylindrical surfaces, 12 shared analytic tangent edges."""
from pathlib import Path
import math,json
from geometry import ROOT,sha,read,V
def audit(step):
 s=read(step);fs=s.Faces();out=[]
 for f in fs:
  if f.geomType()!='CYLINDER':continue
  c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();axis=V(d.X(),d.Y(),d.Z());base=V(p.X(),p.Y(),p.Z());edges=[]
  for e in f.Edges():
   if e.geomType()!='LINE':continue
   v=e.endPoint()-e.startPoint()
   if abs(abs(v.normalized().dot(axis))-1)>1e-8:continue
   adjacent=[g for g in fs if not g.isSame(f) and any(x.isSame(e) for x in g.Edges())]
   assert len(adjacent)==1 and adjacent[0].geomType()=='PLANE',('nonshared seam',len(adjacent))
   point=e.Center();r=point-base-axis*((point-base).dot(axis));n=adjacent[0].normalAt()
   assert abs(r.Length-c.Radius())<1e-7 and abs(abs(r.normalized().dot(n))-1)<1e-7
   edges.append({'edge_length_mm':e.Length(),'point_mm':point.toTuple(),'normal_abs_dot':abs(r.normalized().dot(n))})
  assert len(edges)==2
  out.append({'radius_mm':c.Radius(),'shared_tangent_edges':edges})
 assert len(out)==6
 return {'step_sha256':sha(step),'actual_cylinders':out,'shared_tangent_edges':12,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0298.step');(ROOT/'tangent-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['shared_tangent_edges'])
