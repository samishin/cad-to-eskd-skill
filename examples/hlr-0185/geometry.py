"""Civil educational true extruded parabolic saddle, exact analytical conic."""
from pathlib import Path
import math,json,sys
import cadquery as cq
from OCP.Geom import Geom_Parabola
from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts'
if not SCRIPTS.exists():SCRIPTS=ROOT.parents[2]/'cad-skill-user-work'/'scripts'
assert SCRIPTS.exists(),SCRIPTS;sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def saddle_tool(x=56,z=18,f=8,y0=12,y1=64,circular=False):
 a=math.sqrt((36-z)*4*f);left,right=V(x-a,y0,36),V(x+a,y0,36)
 if circular:e=cq.Edge.makeThreePointArc(left,V(x,y0,z),right)
 else:
  p=Geom_Parabola(gp_Ax2(gp_Pnt(x,y0,z),gp_Dir(0,1,0),gp_Dir(0,0,1)),f)
  e=cq.Edge(BRepBuilderAPI_MakeEdge(p,-a,a).Edge())
 wire=cq.Wire.assembleEdges([e,cq.Edge.makeLine(right,V(x+a,y0,45)),cq.Edge.makeLine(V(x+a,y0,45),V(x-a,y0,45)),cq.Edge.makeLine(V(x-a,y0,45),left)])
 return cq.Solid.extrudeLinear(wire,[],V(0,y1-y0,0)).clean()
def make_model(path,m=None):
 base=box(0,112,0,76,0,36)
 base=base.fuse(box(6+(1 if m=='left_land_shift' else 0),28+(1 if m=='left_land_shift' else 0),12,64,36,40))
 base=base.fuse(box(84,106,12,64,36,43+(1 if m=='right_land_height' else 0)))
 x=56+(1 if m=='saddle_shift' else 0);z=18+(1 if m=='saddle_depth' else 0);f=8+(1 if m=='wrong_focal' else 0)
 y0=12+(1 if m=='saddle_y_shift' else 0);y1=64+(1 if m=='saddle_y_shift' else 0)
 if m=='saddle_length':y1-=1
 base=base.cut(saddle_tool(x,z,f,y0,y1,m=='circle_instead_parabola'))
 for i,h in enumerate(R['blind_holes']):
  if m=='hole_missing' and i==3:continue
  x=h['x']+(1 if m=='hole_shift' and i==1 else 0);y=h['y'];z=h['z']+(1 if m=='right_land_height' and i>=2 else 0)
  d=h['diameter']+(1 if m=='hole_diameter' and i==3 else 0);depth=h['depth']+(1 if m=='hole_depth' and i==0 else 0)
  angle=h['tip_angle']+(2 if m=='hole_tip' and i==2 else 0);ch=h['chamfer']+(.2 if m=='hole_chamfer' and i==1 else 0)
  r=d/2;z0=z-depth;hh=r/math.tan(math.radians(angle/2))
  base=base.cut(cq.Solid.makeCylinder(r,depth+1,V(x,y,z0))) 
  if not (m=='flat_tip' and i==3):base=base.cut(cq.Solid.makeCone(0,r,hh,V(x,y,z0-hh)))
  if not (m=='chamfer_missing' and i==0):base=base.cut(cq.Solid.makeCone(r,r+ch,ch,V(x,y,z-ch)))
 if m=='shift':base=base.translate(V(1,0,0))
 base=base.clean();assert base.isValid() and len(base.Solids())==1
 cq.exporters.export(base,str(path));return base
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,38,-1,(1,0,0)),cut_projection(s,1,24,-1,(1,0,0)),cut_projection(s,0,56,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0185.step')
