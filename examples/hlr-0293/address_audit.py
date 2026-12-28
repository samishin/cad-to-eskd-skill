"""Independent direct paper dimension source address and true stepped retained volume."""
from pathlib import Path
import math,json
import numpy as np
from geometry import ROOT,sha,read,closed_loops
from drawing import actual,HD,VD,F,T,A,B,C
def audit(step):
 f,t,l,a,b,c=actual(str(Path(step).resolve()),sha(step))
 sources={'F':(f['sharp']+f['silhouette'],F),'T':(t['sharp']+t['silhouette'],T),'A':(a['section'],A),'B':(b['section'],B),'C':(c['section'],C)}
 def distance(p,key):
  lines,fn=sources[key];p=np.array(p);d=[]
  for l in lines:
   for x,y in zip(l,l[1:]):
    x,y=np.array(fn(x)),np.array(fn(y));v=y-x
    if np.dot(v,v)>1e-10:d.append(float(np.linalg.norm(p-x-v*np.clip(np.dot(p-x,v)/np.dot(v,v),0,1))))
  return min(d)
 hs=['F','A','A','A','A','B','B','C','C','T','T','T','T']
 vs=['F','T','A','A','B','C','T','T','T']
 assert len(hs)==len(HD) and len(vs)==len(VD)
 out=[]
 for row,key in zip(HD,hs):
  x,y,z,p,q,w=row;pts=[(x,p),(y,q)];ds=[distance(k,key) for k in pts];assert max(ds)<1e-5,('direct source target',row,key,ds);out.append((key,w,pts,ds))
 for row,key in zip(VD,vs):
  x,y,z,p,q,w=row;pts=[(p,y),(q,z)];ds=[distance(k,key) for k in pts];assert max(ds)<1e-5,('direct source target',row,key,ds);out.append((key,w,pts,ds))
 assert abs(a['remaining_volume_mm3']-141408)<1e-5
 assert all(abs(q-z)<1e-5 for q,z in zip(a['piece_areas'],[45*32-12*8,45*32-16*12]))
 assert abs(sum(a['piece_areas'])-2592)<1e-5
 return {'step_sha256':sha(step),'actual_dimension_extension_endpoints':out,'physical_endpoints':2*len(out),'analytic_retained_A_mm3':141408,'actual_retained_A_mm3':a['remaining_volume_mm3'],'removed_join':a['removed_artificial_join'],'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0293.step');(ROOT/'address-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['physical_endpoints'])
