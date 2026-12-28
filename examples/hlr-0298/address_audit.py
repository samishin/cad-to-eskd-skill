"""Extra independent actual dimension endpoints, true section areas and corner setbacks."""
from pathlib import Path
import math,json
import cadquery as cq,numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from geometry import ROOT,sha,read,closed_loops
from drawing import actual,HD,VD,F,T,L,A,B,C,RADS
def audit(step):
 f,t,l,a,b,c=actual(str(Path(step).resolve()),sha(step))
 sources={'F':(f['sharp']+f['silhouette'],F),'T':(t['sharp']+t['silhouette'],T),'L':(l['sharp']+l['silhouette'],L),'A':(a['section'],A),'B':(b['section'],B),'C':(c['section'],C)}
 def distance(p,key):
  lines,fn=sources[key];p=np.array(p);d=[]
  for l in lines:
   for x,y in zip(l,l[1:]):
    x,y=np.array(fn(x)),np.array(fn(y));v=y-x
    if np.dot(v,v)>1e-10:d.append(float(np.linalg.norm(p-x-v*np.clip(np.dot(p-x,v)/np.dot(v,v),0,1))))
  return min(d)
 hs=['T','T','T','L','L'];vs=['T','T','T','A','B','B']
 out=[]
 for row,key in zip(HD,hs):
  x,y,z,p,q,w=row;pts=[(x,p),(y,q)];ds=[distance(k,key) for k in pts];assert max(ds)<1e-5,('direct source target',row,key,ds);out.append((key,w,pts,ds))
 for row,key in zip(VD,vs):
  x,y,z,p,q,w=row;pts=[(p,y),(q,z)];ds=[distance(k,key) for k in pts];assert max(ds)<1e-5,('direct source target',row,key,ds);out.append((key,w,pts,ds))
 assert all(distance(p,'C')<1e-5 for p in [(550,396),(550,400)])
 radius=[]
 for (p,r,u,lead,shelf,lab),key in zip(RADS,['A','B','B']):
  point=(p[0]+r*u[0],p[1]+r*u[1]);d=distance(point,key)
  assert d<.003,('true curve address',lab,d)
  radius.append((lab,point,d))
 s=read(step);areas=[]
 for xyz,normal,want in [((55,0,0),(1,0,0),170+4*math.pi+58),((0,40,0),(0,1,0),240+11*math.pi+66),((0,12,0),(0,1,0),240+6*math.pi+38)]:
  op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*xyz),gp_Dir(*normal)),False);op.Build();assert op.IsDone()
  es=cq.Shape.cast(op.Shape()).Edges();w=cq.Wire.assembleEdges(es);assert w.IsClosed()
  face=cq.Face.makeFromWires(w);assert face.isValid() and abs(face.Area()-want)<1e-5,('actual true cut area',face.Area(),want)
  areas.append((xyz,face.Area(),want))
 # Derive relief classes from actual six cylinders; no flat-state claim.
 ext={}
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  b=f.BoundingBox()
  if b.xmin>0 and b.ymin>=84.9999:ext['N']=(b.xmin,b.xmax)
  elif b.xmin>=119.9999:ext['E']=(b.ymin,b.ymax)
  elif b.xmax<.0001:ext['W']=(b.ymin,b.ymax)
 gaps=[120-ext['N'][1],85-ext['E'][1],ext['N'][0],85-ext['W'][1],ext['E'][0],ext['W'][0]]
 assert max(abs(x-y) for x,y in zip(gaps,[16,13,18,23,8,15]))<1e-5
 return {'step_sha256':sha(step),'actual_dimension_extension_endpoints':out,'physical_endpoints':2*len(out)+2,'actual_radius_addresses':radius,'actual_analytic_cut_areas':areas,'actual_relief_groups_mm':[gaps[:2],gaps[2:4],gaps[4:]],'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0298.step');(ROOT/'address-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['physical_endpoints'],r['actual_analytic_cut_areas'],r['actual_relief_groups_mm'])
