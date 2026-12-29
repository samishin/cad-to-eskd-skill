import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='ebe2151d9c99bd68dc7545539b85da6eff623313dc3e25dedba6efc7178bb9c7'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def ellipse(a,b,x,y,z,vec,angle=0):
 w=cq.Wire.makeEllipse(a,b,V(x,y,z),V(0,0,1),V(math.cos(math.radians(angle)),math.sin(math.radians(angle)),0))
 return cq.Solid.extrudeLinear(w,[],V(*vec))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=ellipse(31 if m=='outer_a'else 30,19 if m=='outer_b'else 18,0,0,0,(0 if m=='vertical_outer'else 11 if m=='shift_outer'else 10,1 if m=='skew_y'else 0,40 if m!='height'else 41))
 if m!='T_missing':s=s.cut(cq.Solid.makeCylinder(5 if m=='T_r'else 4,38 if m=='T_blind'else 42,V(5,11 if m=='T_shift'else 8,0)))
 if m!='A_missing':s=s.cut(cq.Solid.makeCylinder(4 if m=='A_r'else 3,42 if m=='A_through'else 10,V(20,-9 if m=='A_shift'else -6,0 if m=='A_through'else 31 if m=='A_depth'else 32)))
 if m!='B_missing':s=s.cut(ellipse(4,3 if m=='B_axis'else 2,-9 if m=='B_shift'else -10,-7,0,(0,0,42 if m=='B_through'else 8 if m=='B_depth'else 7),90 if m=='B_rotate'else 0))
 if m=='mirror_all':s=s.mirror(V(1,0,0),V(0,0,0))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,8,-1,(1,0,0)),cut_projection(s,1,-6,-1,(1,0,0)),cut_projection(s,1,-7,-1,(1,0,0)),cut_projection(s,0,-10,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0388.step')
