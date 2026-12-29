import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='51261e2b8831b8e67143c2ebf3f8dedc1962e7f4d08f84133802fa37e6407a8a'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def head(r2=8,z1=42):
 a=math.degrees(math.acos((12-r2)/24));u=math.cos(math.radians(a));v=math.sin(math.radians(a))
 p=V(-10+12*u,12*v,32);q=V(-10+12*u,-12*v,32);r=V(14+r2*u,-r2*v,32);t=V(14+r2*u,r2*v,32)
 w=cq.Wire.assembleEdges([cq.Edge.makeCircle(12,V(-10,0,32),V(0,0,1),a,360-a),cq.Edge.makeLine(q,r),cq.Edge.makeCircle(r2,V(14,0,32),V(0,0,1),360-a,360+a),cq.Edge.makeLine(t,p)])
 return cq.Solid.extrudeLinear(w,[],V(0,0,z1-32))
def hexagon(phase,z):
 p=[V(-10+5*math.cos(math.radians(phase+60*i)),5*math.sin(math.radians(phase+60*i)),z)for i in range(6)]
 return cq.Solid.extrudeLinear(cq.Wire.makePolygon(p+[p[0]]),[],V(0,0,42-z))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cyl(7,0,32,-10);h=head(9 if m=='wrong_minor_radius'else 8,43 if m=='wrong_head_height'else 42)
 if m!='remove_socket':h=h.cut(hexagon(30 if m=='rotate_hex_30'else 0,35 if m=='wrong_hex_depth'else 36))
 h=h.cut(cyl(2.5,35 if m=='wrong_minor_through'else 32,43,16 if m=='shift_minor_hole'else 14))
 if m in ('mirror_head_and_minor_180','rotate_head_and_minor_90'):h=h.rotate(V(-10,0,0),V(-10,0,1),180 if m=='mirror_head_and_minor_180'else 90)
 z=12 if m=='shift_stem_flat_z'else 10
 s=s.cut(cq.Solid.makeBox(20,10,10,V(-20,-15 if m=='flip_stem_flat'else 4 if m=='wrong_flat_y'else 5,z)))
 s=s.cut(cyl(2,0,6 if m=='wrong_H_depth'else 5,-9 if m=='shift_bottom_H'else -10))
 s=s.fuse(h).clean();assert s.isValid()and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,-10,1,(0,1,0)),cut_projection(s,2,15,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0408.step')
