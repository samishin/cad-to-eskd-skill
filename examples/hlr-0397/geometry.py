import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='5e89955e41e6d36973de07194e87687e47214d9b3f50a0efc44e3e306e712b48'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def ellipse(a,b,x,y,z0,z1,angle=0):
 w=cq.Wire.makeEllipse(a,b,V(x,y,z0),V(0,0,1),V(math.cos(math.radians(angle)),math.sin(math.radians(angle)),0))
 return cq.Solid.extrudeLinear(w,[],V(0,0,z1-z0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cyl(39 if m=='wrong_flange_r'else 38,0,7).fuse(cyl(30,7,40)).clean()
 step=19 if m=='wrong_well_step_z'else 18
 s=s.cut(cyl(21 if m=='wrong_well_radius'else 20,8,step),cyl(24,step,40)).clean()
 x,y=(6,-3)if m=='shift_island_and_ellipse_x'else(4,3)if m=='mirror_island_and_ellipse_y'else(4,-3)
 if m!='remove_island':
  island=cyl(8,9 if m=='island_not_integral'else 8,27 if m=='wrong_island_top'else 26,x,y)
  s=s.fuse(island).clean()
  if m!='missing_ellipse':
   a,b=(3,2);s=s.cut(ellipse(a,b,x+(1 if m=='shift_ellipse_only'else 0),y,19 if m=='wrong_ellipse_depth'else 20,27 if m=='wrong_island_top'else 26,90 if m=='ellipse_axes_swap'else 0))
 if m!='missing_lower_hole':
  hx,hy=(0,-31)if m=='shift_lower_hole_azimuth'else(-31,0)
  s=s.cut(cyl(3,0,8 if m=='lower_hole_through'else 5 if m=='lower_hole_wrong_depth'else 4,hx,hy))
 s=s.clean();assert s.isValid();cq.exporters.export(s,str(path),exportType='STEP')
def axial_A(s):
 g=cut_projection(s,1,-3,-1,(1,0,0))
 from section_geometry import basis,sample,closed_loops
 face=s.intersect(cq.Face.makePlane(400,400,V(0,-3,20),V(0,-1,0)));assert len(face.Faces())==1
 n,x,y=basis((0,-1,0),(1,0,0));boundary=[];open_edges=[]
 for w in face.Faces()[0].Wires():
  rows=[[(p.dot(x),p.dot(y))for p in sample(e)]for e in w.Edges()]
  if w.IsClosed():boundary.extend(rows)
  else:open_edges.extend(rows)
 assert len(open_edges)==1 and len(open_edges[0])==2 and all(math.dist(a,b)<1e-5 for a,b in zip(sorted(open_edges[0]),[(-31,0),(-31,4)])),open_edges
 assert len(closed_loops(boundary))==1 and len(g['section'])==len(boundary)+1
 g['section']=boundary;g['tangent_zero_area']=open_edges;g['material_section_area']=face.Area();return g
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),axial_A(s),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,23,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0397.step')
