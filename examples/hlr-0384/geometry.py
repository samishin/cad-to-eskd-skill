import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='f3fb8746a0ee577948b0cf161f6e6e660d66398f6d9b9a36224072d3c5f8af3a'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def sector(ri,ro,a=90,h=30):
 theta=math.radians(a);mid=theta/2
 def q(r,t):return V(r*math.cos(t),r*math.sin(t),0)
 w=cq.Wire.assembleEdges([cq.Edge.makeLine(q(ri,0),q(ro,0)),cq.Edge.makeThreePointArc(q(ro,0),q(ro,mid),q(ro,theta)),cq.Edge.makeLine(q(ro,theta),q(ri,theta)),cq.Edge.makeThreePointArc(q(ri,theta),q(ri,mid),q(ri,0))])
 return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def envelope(m=None):
 s=sector(21 if m=='inner_r'else 20,51 if m=='outer_r'else 50,85 if m=='angle'else 90)
 sl=.10 if m=='slope'else 0 if m=='flat_top'else .12
 h=13 if m=='height'else 12
 pts=[V(x,-1,z)for x,z in[(-1,-1),(60,-1),(60,h+60*sl),(-1,h-sl)]];w=cq.Wire.makePolygon(pts+[pts[0]]);body=cq.Solid.extrudeLinear(w,[],V(0,62,0))
 if m=='slope_y':body=body.rotate(V(0,0,0),V(0,0,1),90).translate(V(60,0,0))
 return s.intersect(body).clean()
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=envelope(m)
 if m!='T_missing':
  x,y=(30,19)if m=='T_shift'else(30,15)
  s=s.cut(cq.Solid.makeCylinder(5 if m=='T_r'else 4,25 if m!='T_blind'else 10,V(x,y,0)))
 if m!='B_missing':
  x,y=(20,35)if m=='B_shift'else(15,35)
  s=s.cut(cq.Solid.makeCylinder(4 if m=='B_r'else 3,30 if m=='B_through'else 6 if m=='B_depth'else 5,V(x,y,0)))
 if m=='mirror_all':
  s=s.mirror(V(1,-1,0),V(0,0,0))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,15,-1,(1,0,0)),cut_projection(s,0,15,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0384.step')
