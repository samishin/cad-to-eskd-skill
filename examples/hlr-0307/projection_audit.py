"""Actual projected curve support and out-of-bounds rejection, without clipping HLR."""
from pathlib import Path
import math,json
import cadquery as cq
from geometry import ROOT,sha,read,hlr,V
def audit(step):
 s=read(step);bb=s.BoundingBox()
 records=[]
 for name,n,u,bounds in [('front',(0,-1,0),(1,0,0),(0,102,-10,10)),('top',(0,0,1),(1,0,0),(0,102,-12,105)),('right',(1,0,0),(0,1,0),(-12,105,-10,10))]:
  g=hlr(s,n,u);nv=V(*n);uv=V(*u);vv=nv.cross(uv);curves=g['sharp']+g['silhouette'];p=[z for l in curves for z in l]
  got=[min(q[0] for q in p),max(q[0] for q in p),min(q[1] for q in p),max(q[1] for q in p)]
  assert max(abs(x-y) for x,y in zip(got,bounds))<.002,('actual projected bounds',name,got,bounds)
  # Representative physical 3-D sight lines independently touching actual solid.
  # Sample endpoints and central points of every actual silhouette curve,
  # plus sparse sharp paths; this is support, not a universal HLR solver proof.
  ds=[]
  for l in g['silhouette']+g['sharp'][::max(1,len(g['sharp'])//10)]:
   for q in [l[0],l[len(l)//2],l[-1]]:
    a=uv*q[0]+vv*q[1];edge=cq.Edge.makeLine(a-nv*160,a+nv*160)
    d=s.distance(edge);ds.append(d)
    assert d<.005,('physical projected ray unsupported',name,q,d)
  records.append({'view':name,'actual_projected_bounds_mm':got,'physical_ray_support_count':len(ds),'max_distance_mm':max(ds)})
 # Same actual solid, known defective alternate exact HLR in left view:
 g=hlr(s,(-1,0,0),(0,-1,0));p=[z for l in g['sharp']+g['silhouette'] for z in l];bad=[min(q[0] for q in p),max(q[0] for q in p)]
 assert bad[0]<-105.01 or bad[1]>12.01,'known alternate no longer defective; re-evaluate selection'
 return {'step_sha256':sha(step),'views':records,'rejected_alternate_left_HLR_bounds_mm':bad,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0307.step');(ROOT/'projection-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
