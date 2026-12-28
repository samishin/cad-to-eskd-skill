"""Actual plane address witness independent of constructor and drawing dimensions."""
import json,math,hashlib
from pathlib import Path
from geometry import read_model,ROOT
def proof(path):
 s=read_model(path);allplanes=[]
 for f in s.Faces():
  if f.geomType()=='PLANE':
   allplanes.append({'normal':f.normalAt().toTuple(),'center':f.Center().toTuple(),'area':f.Area(),'vertices':[v.toTuple() for v in f.Vertices()]})
 def locate(name,n,coord,axis,area,vertices=()):
  found=[q for q in allplanes if math.dist(q['normal'],n)<.001 and abs(q['center'][axis]-coord)<.001 and abs(q['area']-area)<.002]
  assert len(found)==1,('true plane address',name)
  assert all(any(math.dist(v,w)<.001 for w in found[0]['vertices']) for v in vertices),('outer vertices',name)
  q=found[0].copy();q['address']=name;return q
 vs=[]
 vs.append(locate('outer_bottom',(0,0,-1),0,2,110*80,[(0,0,0),(110,0,0),(0,80,0),(110,80,0)]))
 vs.append(locate('outer_low_top',(0,0,1),32,2,62*80-math.pi*7**2,[(0,0,32),(62,0,32),(0,80,32),(62,80,32)]))
 vs.append(locate('outer_step',(-1,0,0),62,0,20*80,[(62,0,32),(62,0,52),(62,80,32),(62,80,52)]))
 vs.append(locate('outer_high_top',(0,0,1),52,2,34*80-math.pi*4.5**2,[(62,0,52),(96,0,52),(62,80,52),(96,80,52)]))
 norm=math.hypot(14,6);vs.append(locate('outer_sloped',(6/norm,0,14/norm),103,0,80*norm,[(96,0,52),(110,0,46),(96,80,52),(110,80,46)]))
 for name,n,c,ax,area in [('P1L_shoulder',(-1,0,0),10,0,math.pi*(10**2-6**2)),('P1R_shoulder',(1,0,0),103,0,math.pi*(8**2-6**2)),('P2F_shoulder',(0,-1,0),11,1,math.pi*(9**2-5**2)),('P2R_shoulder',(0,1,0),71,1,math.pi*(7**2-5**2)),('P3_floor',(0,0,1),24,2,math.pi*4.5**2),('P4_floor',(0,0,1),23,2,math.pi*4**2),('P4T_shoulder',(0,0,1),28,2,math.pi*(7**2-4**2))]:
  vs.append(locate(name,n,c,ax,area))
 return {'scope':'actual outer vertices and cylindrical cut floor/shoulder planes only','step_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'actual_plane_addresses':vs}
if __name__=='__main__':
 r=proof(ROOT/'SPURV-0367.step');(ROOT/'outer-plane-witness.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('actual independently confirmed planes',len(r['actual_plane_addresses']))
