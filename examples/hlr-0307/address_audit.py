"""Actual printed dimension endpoints on native projection/section geometry."""
from pathlib import Path
import math,json,numpy as np
from geometry import ROOT,sha,read,closed_loops
from drawing import actual,HD,VD,F,T,L,FN,CENTERS,RADS,DIAM,q
def audit(step):
 f,t,l,sec=actual(str(Path(step).resolve()),sha(step))
 sources={'T':(t['sharp']+t['silhouette'],T)}
 for i,(g,fn) in enumerate(zip(sec,FN)):sources[str(i)]=(g['section'],fn)
 def vectors(key):
  lines,fn=sources[key];p=np.array([(fn(x),fn(y)) for l in lines for x,y in zip(l,l[1:])]);return p[:,0,:],p[:,1,:]
 vec={key:vectors(key) for key in sources}
 def distance(point,key):
  a,b=vec[key];v=b-a;p=np.array(point)-a;k=np.clip(np.sum(p*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
  return float(np.min(np.linalg.norm(p-k[:,None]*v,axis=1)))
 hs=['T','T']+['0','0','1','1','2','2'];vs=['T','T','T']+['0','0','1','1','2','2']
 out=[]
 for row,key in zip(HD,hs):
  x,y,z,p,q0,w=row;pts=[(x,p),(y,q0)];ds=[distance(k,key) for k in pts];assert max(ds)<.006,('actual width/length address',row,key,ds);out.append((key,w,pts,ds))
 for row,key in zip(VD,vs):
  x,y,z,p,q0,w=row;pts=[(p,y),(q0,z)];ds=[distance(k,key) for k in pts];assert max(ds)<.006,('actual height/length address',row,key,ds);out.append((key,w,pts,ds))
 rads=[]
 for (c,r,u,lead,shelf,lab,kind),key in zip(RADS+DIAM,['0','0','1','1','2','2','3','3','4','4']):
  p=(c[0]+r*u[0],c[1]+r*u[1]);d=distance(p,key);assert d<.006,('actual arc address',key,lab,d)
  rads.append((key,lab,p,d))
 return {'step_sha256':sha(step),'actual_dimension_extension_endpoints':out,'physical_endpoints':2*len(out),'actual_radius_diameter_addresses':rads,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0307.step');(ROOT/'address-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['physical_endpoints'],len(r['actual_radius_diameter_addresses']))
