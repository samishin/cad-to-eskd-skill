"""Civil educational prism: asymmetric stopped profile recessed into inclined face."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
 if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def prism(points,y0,y1):
 wire=cq.Wire.makePolygon([cq.Vector(x,y0,z) for x,z in points],close=True)
 return cq.Solid.extrudeLinear(wire,[],cq.Vector(0,y1-y0,0))
def map_uv(u,v,x=32,h=18,theta=15):
 a=math.radians(theta);return x+u*math.cos(a)+v*math.sin(a),h+x*math.tan(a)+u*math.sin(a)-v*math.cos(a)
def make_model(path,mutation=None):
 r=copy.deepcopy(R);b,p,m=r['body'],r['slot'],r['holes'];v=p['vertices_uv']
 changes={'body_x':(b,'x',.5),'body_y':(b,'y',.5),'left_height':(b,'left_height',.4),'slope':(b,'slope_angle_deg',1),'slot_origin':(p,'reference_x',.6),'slot_start':(p,'y_start',.6),'slot_end':(p,'y_end',.6),'hole_diameter':(m,'diameter',.5)}
 if mutation in changes:k,key,d=changes[mutation];k[key]+=d
 for label,i,j,d in [('throat_left',0,0,-.5),('throat_right',1,0,.5),('floor_right',2,0,1),('floor_left',3,0,-1),('floor_slope',2,1,.6)]:
  if mutation==label:v[i][j]+=d
 if mutation=='depth':
  v[2][1]+=.5;v[3][1]+=.5
 if mutation=='equal_foot':v[2][0]=9;v[3][0]=-9
 if mutation=='hole1_x':m['xy'][0][0]+=.5
 if mutation=='hole2_y':m['xy'][1][1]+=.5
 L,W,H,a=b['x'],b['y'],b['left_height'],b['slope_angle_deg']
 s=prism([(0,0),(L,0),(L,H+L*math.tan(math.radians(a))),(0,H)],0,W)
 # Continue vertical local walls 1 mm outside the sloping surface to guarantee a clean cut.
 poly=[(v[0][0],-1),(v[1][0],-1),*v[1:],v[0]]
 s=s.cut(prism([map_uv(u,d,p['reference_x'],H,a) for u,d in poly],p['y_start'],p['y_end']))
 for x,y in m['xy']:s=s.cut(cq.Solid.makeCylinder(m['diameter']/2,H+L+2,cq.Vector(x,y,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,40,-1,(1,0,0)),cut_projection(s,0,32,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0171.step')
