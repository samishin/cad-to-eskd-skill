from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'thickness':25,'shelf_start_x':92,'shelf_slope':17}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('top','x',45),('top','y',-4),('top','diameter',15),('top','depth',13),('top','counterbore_diameter',23),('top','counterbore_depth',5),('bottom','x',79),('bottom','y',11),('bottom','diameter',13),('bottom','depth',14),('bottom','counterbore_diameter',19),('bottom','counterbore_depth',6)]:
  if mutation==group+'_'+k:n[group+'_bore'][k]=v
 v=n['vertices'];r=n['arc_radius'];cx,cy=n['arc_center']
 if mutation=='arc_r':r=23;v[5][1]=-r;v[6][1]=r
 if mutation=='lower_step_x':v[1][0]=v[2][0]=32
 if mutation=='lower_step_y':v[2][1]=v[3][1]=-29
 if mutation=='upper_step_x':v[7][0]=v[8][0]=67
 if mutation=='upper_step_y':v[8][1]=v[9][1]=31
 h=n['thickness'];x0=n['shelf_start_x'];k=math.tan(math.radians(n['shelf_slope']))
 w=cq.Workplane('XY').moveTo(*v[0])
 for p in v[1:6]:w=w.lineTo(*p)
 w=w.threePointArc((cx+r,cy),v[6])
 for p in v[7:]:w=w.lineTo(*p)
 s=w.close().extrude(h).val()
 pts=[cq.Vector(x0,-50,h),cq.Vector(130,-50,h-k*(130-x0)),cq.Vector(130,-50,h+10),cq.Vector(x0,-50,h+10)]
 wire=cq.Wire.makePolygon(pts+[pts[0]]);s=s.cut(cq.Solid.extrudeLinear(wire,[],cq.Vector(0,100,0)))
 for group in ('top','bottom'):
  q=n[group+'_bore'];top=(group=='top')
  if mutation=='swap_entries':top=not top
  z=h if top else 0;sg=-1 if top else 1
  for d,l in ((q['diameter'],q['depth']),(q['counterbore_diameter'],q['counterbore_depth'])):
   s=s.cut(cq.Solid.makeCylinder(d/2,l+1,cq.Vector(q['x'],q['y'],z-sg),cq.Vector(0,0,sg)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def analytic_visible_plan_arc(s,g,sign):
 # The HLR silhouette of the semicylinder may be approximated as a curved polyline
 # by the kernel. Use an analytically sampled actual BRep circular arc only after
 # HLR independently confirms the full visible arc and its two physical endpoints.
 from OCP.BRepTools import BRepTools
 candidates=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction()
  if c.Radius()>15 and abs(d.Z())>.999999:
   u0,u1,_,_=BRepTools.UVBounds_s(f.wrapped)
   if abs(u1-u0-math.pi)<1e-5:candidates.append((c.Radius(),p.X(),sign*p.Y()))
 if len(candidates)!=1:raise ValueError('unique actual semicylinder required')
 r,x,y=candidates[0];top=(x,y+r);bottom=(x,y-r)
 matches=[]
 for i,row in enumerate(g['sharp']):
  if len(row)>20 and (math.dist(row[0],top)+math.dist(row[-1],bottom)<1e-4 or math.dist(row[0],bottom)+math.dist(row[-1],top)<1e-4):
   err=max(abs(math.hypot(a-x,b-y)-r) for a,b in row)
   if err<.25 and min(a for a,b in row)>x-1e-5:matches.append((i,row,err))
 if len(matches)!=1:raise ValueError('HLR visibility of full plan arc not established')
 i,row,err=matches[0];a0=math.pi/2 if math.dist(row[0],top)<1e-4 else -math.pi/2
 g=copy.deepcopy(g);g['sharp'][i]=[(x+r*math.cos(a0*(1-2*j/360)),y+r*math.sin(a0*(1-2*j/360))) for j in range(361)]
 g['analytic_plan_arc']={'actual_radius':r,'actual_center':[x,y],'raw_HLR_max_radial_deviation_mm':err,'raw_HLR_points':len(row),'analytic_points':361}
 return g
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),analytic_visible_plan_arc(s,hlr(s,(0,0,1),(1,0,0)),1),cut_projection(s,1,-6,-1,(1,0,0)),cut_projection(s,1,9,-1,(1,0,0)),analytic_visible_plan_arc(s,hlr(s,(0,0,-1),(1,0,0)),-1)
if __name__=='__main__':model(ROOT/'SPURV-0164.step')
