import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
from rational_ruled import exact_ruled
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='ed85cc5005a9435b23cba85b56eb5dc3fbca7dac8c4ca3aede747f6d62f702eb'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 ss=[list(x)for x in [(0,4,-2,9),(12,4,-2,9),(20,0,0,16),(50,0,0,16),(59,-3,4,10),(76,-3,4,10)]]
 if m=='mirror_y_centers':
  for a in ss:a[2]*=-1
 if m=='wrong_upper_center':
  for a in ss[4:]:a[1]+=1
 if m=='wrong_lower_transition_end':ss[2][0]+=1
 if m=='wrong_station_z':ss[3][0]-=1
 if m=='wrong_radii':ss[4][3]+=1;ss[5][3]+=1
 if m=='nonlinear_center_path':ss.insert(2,[16,3,-.25,12.5])
 solids=[]
 for a,b in zip(ss,ss[1:]):
  z,x,y,r=a;Z,X,Y,R=b
  if (x,y,r)==(X,Y,R):s=cq.Solid.makeCylinder(r,Z-z,V(x,y,z))
  else:s=exact_ruled(a,b)
  solids.append(s)
 s=solids[0].fuse(*solids[1:]).clean()
 if m!='missing_lower_hole':s=s.cut(cq.Solid.makeCylinder(3,7 if m=='wrong_lower_depth'else 6,V(6 if m=='shift_lower_bore'else 4,2 if m=='mirror_y_centers'else -2,0)))
 a,b=(30,42)if m=='shift_seat_and_side_bore'else(28,40);x=14 if m=='wrong_flat_x'else 13
 if m!='seat_omitted':s=s.cut(cq.Solid.makeBox(30,40,b-a,V(x,-20,a)))
 if m!='missing_side_hole':
  z=36 if m in ('shift_seat_and_side_bore','shift_side_bore_z')else 34
  floor=-20 if m=='through_instead_of_blind'else 8 if m=='wrong_side_bore_depth'else 9
  s=s.cut(cq.Solid.makeCylinder(2,20-floor,V(floor,0,z),V(1,0,0)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def axial_A(s):
 g=cut_projection(s,1,-2,-1,(1,0,0))
 # Plane exactly tangent to K bore: OCC Section includes a zero-area open generator.
 # Real Boolean face's closed wire defines hatching; only exact independent tangent segment excluded.
 from section_geometry import basis,sample,closed_loops
 face=s.intersect(cq.Face.makePlane(400,400,V(0,-2,38),V(0,-1,0)))
 assert len(face.Faces())==1
 n,x,y=basis((0,-1,0),(1,0,0));boundary=[];open_edges=[]
 for w in face.Faces()[0].Wires():
  rows=[[(p.dot(x),p.dot(y))for p in sample(e)]for e in w.Edges()]
  if w.IsClosed():boundary.extend(rows)
  else:open_edges.extend(rows)
 assert len(open_edges)==1 and len(open_edges[0])==2 and all(math.dist(a,b)<1e-5 for a,b in zip(sorted(open_edges[0]),[(9,34),(13,34)])),open_edges
 assert len(closed_loops(boundary))==1 and len(g['section'])==len(boundary)+1
 g['section']=boundary;g['tangent_zero_area']=open_edges;g['material_section_area']=face.Area()
 return g
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),axial_A(s),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,16,1,(1,0,0)),cut_projection(s,2,54.5,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0396.step')
