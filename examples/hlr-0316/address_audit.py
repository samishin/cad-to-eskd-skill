"""Actual direct dimension endpoints and distinguishable full-cut rear contours."""
from pathlib import Path
import math,json,numpy as np
from geometry import ROOT,sha,read,closed_loops
from drawing import actual,HD,VD,F,T,A,B,C,RADS
def audit(step):
 f,t,a,b,c=actual(str(Path(step).resolve()),sha(step))
 sources={'F':(f['sharp']+f['silhouette'],F),'T':(t['sharp']+t['silhouette'],T),'A':(a['section'],A),'B':(b['section'],B),'C':(c['section'],C)}
 def vectors(key):
  lines,fn=sources[key];p=np.array([(fn(x),fn(y)) for l in lines for x,y in zip(l,l[1:])]);return p[:,0,:],p[:,1,:]
 vec={key:vectors(key) for key in sources}
 def distance(point,key):
  a,b=vec[key];v=b-a;p=np.array(point)-a;k=np.clip(np.sum(p*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
  return float(np.min(np.linalg.norm(p-k[:,None]*v,axis=1)))
 hs=['F']*7+['T']*4;vs=['F']*3+['T']*7+['B','B','C','C']
 assert len(hs)==len(HD) and len(vs)==len(VD)
 out=[]
 for row,key in zip(HD,hs):
  x,y,z,p,q,w=row;pts=[(x,p),(y,q)];ds=[distance(k,key) for k in pts];assert max(ds)<.006,('actual width/length address',row,key,ds);out.append((key,w,pts,ds))
 for row,key in zip(VD,vs):
  x,y,z,p,q,w=row;pts=[(p,y),(q,z)];ds=[distance(k,key) for k in pts];assert max(ds)<.006,('actual height/length address',row,key,ds);out.append((key,w,pts,ds))
 rads=[]
 for (c0,r,u,lead,shelf,lab,kind),key in zip(RADS,['F','T','T']):
  p=(c0[0]+r*u[0],c0[1]+r*u[1]);d=distance(p,key);assert d<.006,('actual arc address',key,lab,d);rads.append((key,lab,p,d))
 assert distance((153,102),'F')<.006,'actual channel aperture leader'
 rear={}
 for key,g,fn in [('A',a,A),('B',b,B),('C',c,C)]:
  hits=[]
  for line in g['full']['sharp']+g['full']['silhouette']:
   for x,y in zip(line,line[1:]):
    p=fn(((x[0]+y[0])/2,(x[1]+y[1])/2));dt=distance(p,key)
    if dt>.6:hits.append((p,dt))
  rear[key]={'actual_distinct_midpoints':len(hits),'max_distance_mm':max((q[1] for q in hits),default=0),'representative':hits[:8]}
 assert rear['A']['actual_distinct_midpoints']>0
 return {'step_sha256':sha(step),'actual_dimension_extension_endpoints':out,'physical_endpoints':2*len(out),'actual_radius_addresses':rads,'actual_distinct_rear_witnesses':rear,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0316.step');(ROOT/'address-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['physical_endpoints'],r['actual_distinct_rear_witnesses'])
