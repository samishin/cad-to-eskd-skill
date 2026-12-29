import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='2e5fcd240137dcfe5192277ddacc2c653edba769e7d9691d3c06fbb275b08dcb'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def ellipse(a,b,x,y,z0,z1,angle=0):
 # The major axis is local Y for semiaxes4/6; construct axes explicitly.
 if a<b:a,b=b,a;angle+=90
 w=cq.Wire.makeEllipse(a,b,V(x,y,z0),V(0,0,1),V(math.cos(math.radians(angle)),math.sin(math.radians(angle)),0))
 return cq.Solid.extrudeLinear(w,[],V(0,0,z1-z0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cyl(10,0,16).fuse(cyl(18,16,56),cyl(12,56,70)).clean()
 px,py=(-18,0)if m=='mirror_both_scallops'else(0,18)if m=='rotate_P_90'else(18,0)
 qx,qy=(18,0)if m=='mirror_both_scallops'else(0,-18)if m=='rotate_Q_90'else(-18,0)
 pz,qz=((39,51),(22,34))if m=='swap_P_Q_axial_bands'else((22,34),(39,51))
 if m=='P_wrong_depth':pz=(22,35)
 if m=='Q_wrong_depth':qz=(39,52)
 if m=='P_through_axial':pz=(16,56)
 if m=='Q_through_axial':qz=(16,56)
 if m!='missing_P':s=s.cut(cyl(6 if m=='P_r_changed'else 5,*pz,px,py)).clean()
 if m!='missing_Q':s=s.cut(ellipse(4,7 if m=='Q_axes_wrong'else 6,qx,qy,*qz,90 if m in('rotate_Q_90','Q_rotation_without_center_rotation')else 0)).clean()
 if m!='missing_H':s=s.cut(cyl(3,0,70 if m=='H_through'else 7 if m=='H_wrong_floor'else 6,4 if m=='shift_H'else 2,-1)).clean()
 assert s.isValid()and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,-1,-1,(1,0,0)),cut_projection(s,2,28,1,(1,0,0)),cut_projection(s,2,45,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0402.step')
