import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;V=cq.Vector
RAW_SHA='ee494f278325a678d559986dc0472a4f9d0dd13a324db193225c04310a6b68af'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def capsule(x0,x1,y,r,z,h):
 a,b,c,d=V(x0,y-r,z),V(x1,y-r,z),V(x1,y+r,z),V(x0,y+r,z)
 w=cq.Wire.assembleEdges([cq.Edge.makeLine(a,b),cq.Edge.makeThreePointArc(b,V(x1+r,y,z),c),cq.Edge.makeLine(c,d),cq.Edge.makeThreePointArc(d,V(x0-r,y,z),a)])
 return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);body=box(0,161 if m=='base_L'else 160,0,100,0,12)
 if m!='P1_missing':body=body.cut(capsule(40,65,13 if m=='P1_shift'else 12,5 if m=='P1_R'else 4,1 if m=='P1_blind'else -1,13))
 if m=='P2_square':body=body.cut(box(105,138,7,17,7,13))
 else:body=body.cut(capsule(110,133,13 if m=='P2_shift'else 12,5,-1 if m=='P2_through'else 7,14 if m=='P2_through'else 6))
 if m!='P3_missing':body=body.cut(box(130,148,1 if m=='P3_closed'else -1,6 if m=='P3_closed'else 5,8 if m=='P3_depth'else 9,13))
 strip=box(0,100,0,18,12,25).fuse(box(15,85,0 if m=='W2_flip'else 12,6 if m=='W2_flip'else 18,25,30 if m=='W2_h'else 29))
 if m!='P4_missing':strip=strip.cut(box(30,64,5 if m=='P4_shift'else 4,10 if m=='P4_shift'else 9,20 if m=='P4_depth'else 21,26))
 if m!='P5_missing':strip=strip.cut(box(70,83,1 if m=='P5_closed'else -1,6 if m=='P5_closed'else 5,16 if m=='P5_depth'else 17,26))
 # Small different angle remains inside base; not a functional fixture.
 strip=strip.rotate(V(0,0,0),V(0,0,1),29 if m=='angle'else 30).translate(V(31 if m=='origin_shift'else 30,25,0))
 body=body.fuse(strip).clean();assert body.isValid()and len(body.Solids())==1,'one solid';cq.exporters.export(body,str(path),exportType='STEP')
def local_cuts(s):
 p=s.translate(V(-30,-25,0)).rotate(V(0,0,0),V(0,0,1),-30)
 return (cut_projection(p,0,45,1,(0,1,0)),cut_projection(p,0,76,1,(0,1,0)))
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,12,-1,(1,0,0)),*local_cuts(s)
if __name__=='__main__':make_model(ROOT/'SPURV-0360.step')
