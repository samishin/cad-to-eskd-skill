"""Physical source addresses; distinguish selected axes from actual contours."""
from pathlib import Path
import math,json
import numpy as np
from geometry import ROOT,sha,read,N,closed_loops
from drawing import actual,HD,VD,F,T,L,A,B,C,D,RAD,DIAM,AX0,AX1,DC,co,si
def audit(step):
 f,t,l,a,b,d,c=actual(str(Path(step).resolve()),sha(step))
 sources={'F':(f['sharp']+f['silhouette'],F),'T':(t['sharp']+t['silhouette'],T),'L':(l['sharp']+l['silhouette'],L),'A':(a['section'],A),'B':(b['section'],B),'C':(c['section'],C),'D':(d['sharp']+d['silhouette'],D)}
 def vectors(key):
  lines,fn=sources[key];p=np.array([(fn(x),fn(y)) for l in lines for x,y in zip(l,l[1:])]);return p[:,0,:],p[:,1,:]
 vec={key:vectors(key) for key in sources}
 def distance(p,key):
  a,b=vec[key];v=b-a;q=np.array(p)-a;f=np.clip(np.sum(q*v,axis=1)/np.maximum(np.sum(v*v,axis=1),1e-20),0,1)
  return float(np.min(np.linalg.norm(q-f[:,None]*v,axis=1)))
 s=read(step);fs=s.Faces()
 # derive actual local circular end centers and ellipse center, rather than
 # regarding centers as physical contours.
 centers={}
 for f0 in fs:
  if f0.geomType()!='PLANE':continue
  p=f0.Center().toTuple();n=f0.normalAt().toTuple()
  if abs(f0.Area()-math.pi*121)<.001:
   if abs(n[2]-1)<1e-7:centers['T']=T((p[0],p[1]))
   elif abs(n[1]-1)<1e-7:centers['Lboss']=L((-p[0],p[2]))
  if abs(f0.Area()-math.pi*81)<.001 and abs(np.dot(n,N)-1)<1e-7:
   center=np.array(p);n=np.array(n);pbase=center-(center[0]-120)/n[0]*n
   centers['A']=A((pbase[0],pbase[2]));centers['Taxis']=T((pbase[0],pbase[1]));centers['D']=D((center[1],-si*center[0]+co*center[2]))
 for e in s.Edges():
  if e.geomType()=='ELLIPSE':
   e0=e._geomAdaptor().Ellipse()
   if abs(e0.MajorRadius()-16)<.001 and abs(e0.MinorRadius()-13)<.001:
    p=e0.Location();centers['Lell']=L((-p.X(),p.Z()))
 assert set(centers)=={'T','Lboss','A','Taxis','D','Lell'}
 hs=['F','F','F','L','L','L','T','C','B'];vs=['F','F','F','F','L','L','L','T','T','T','T','A']
 out=[]
 def addr(p,key):
  dt=distance(p,key)
  if dt<.003:return {'point_mm':p,'type':'actual contour','distance_mm':dt}
  alternatives={'T':['T','Taxis'],'L':['Lboss','Lell'],'A':['A'],'D':['D']}.get(key,[])
  for a in alternatives:
   if math.dist(p,centers[a])<1e-5:return {'point_mm':p,'type':'actual derived center','source':a}
  raise AssertionError(('physical extension target',key,p,dt))
 for row,key in zip(HD,hs):
  x,y,z,p,q,w=row;out.append((key,w,[addr((x,p),key),addr((y,q),key)]))
 for row,key in zip(VD,vs):
  x,y,z,p,q,w=row;out.append((key,w,[addr((p,y),key),addr((q,z),key)]))
 radial=[]
 for (p,r,u,lead,shelf,lab),key in zip([RAD]+DIAM,['F','T','L','D']):
  point=(p[0]+r*u[0],p[1]+r*u[1]);dt=distance(point,key);assert dt<.003,('true contour radial address',lab,dt)
  radial.append((lab,point,dt))
 for tip,key in [((106,300),'T'),((AX1[0]-3*si,AX1[1]-3*co),'A')]:assert distance(tip,key)<.003,'true physical Ra end'
 # Observe candidate rear contour only if actual midpoint is beyond 0.6mm
 # from actual cut-section boundary. Coincident sample-splits aren't rear.
 rear={}
 for key,g,fn in [('A',a,A),('B',b,B),('C',c,C)]:
  hits=[]
  for line in g['full']['sharp']+g['full']['silhouette']:
   for x,y in zip(line,line[1:]):
    p=fn(((x[0]+y[0])/2,(x[1]+y[1])/2));dt=distance(p,key)
    if dt>.6:hits.append((p,dt))
  rear[key]={'actual_distinct_midpoints':len(hits),'max_distance_mm':max((q[1] for q in hits),default=0),'representative':hits[:8]}
 assert rear['A']['actual_distinct_midpoints']>0
 return {'step_sha256':sha(step),'actual_dimension_extension_endpoints':out,'physical_endpoints':2*len(out),'actual_radius_addresses':radial,'actual_derived_centers':centers,'actual_distinct_rear_witnesses':rear,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0301.step');(ROOT/'address-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['physical_endpoints'],r['actual_distinct_rear_witnesses'])
