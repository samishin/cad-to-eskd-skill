from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def radial(r,a):a=math.radians(a);return r*math.cos(a),r*math.sin(a)
def height(x,slope=20,h=22):return h+math.tan(math.radians(slope))*(x-20)
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'inner_r':21,'outer_r1':56,'outer_r2':66,'slope_deg':22,'height_at_x20':23}.items():
  if mutation==k:n[k]=v
 for i,v in enumerate((-42,18,73)):
  if mutation==f'angle{i}':n['angles'][i]=v
 for k,sub,v in [('through','x',38),('through','y',2),('through','diameter',9),('blind','x',47),('blind','y',22),('blind','diameter',11),('blind','depth',13),('blind','cone_included_angle',118)]:
  if mutation==k+'_'+sub:n[k+'_hole'][sub]=v
 ri,r1,r2=n['inner_r'],n['outer_r1'],n['outer_r2'];a,b,c=n['angles']
 w=cq.Workplane('XY').moveTo(*radial(ri,a)).lineTo(*radial(r1,a)).threePointArc(radial(r1,(a+b)/2),radial(r1,b)).lineTo(*radial(r2,b)).threePointArc(radial(r2,(b+c)/2),radial(r2,c)).lineTo(*radial(ri,c)).threePointArc(radial(ri,(a+c)/2),radial(ri,a)).close()
 s=w.extrude(60).val()
 # exact top half-space wedge, x-z plane extruded along y. Not a separate fused rib or arbitrary offset.
 l=-5;h=80;sl=n['slope_deg'];hh=n['height_at_x20'];pts=[cq.Vector(l,-80,0),cq.Vector(h,-80,0),cq.Vector(h,-80,height(h,sl,hh)),cq.Vector(l,-80,height(l,sl,hh))]
 wire=cq.Wire.makePolygon(pts+[pts[0]]);solid=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,160,0));s=s.intersect(solid)
 normal=cq.Vector(-math.sin(math.radians(sl)),0,math.cos(math.radians(sl)));inside=-normal
 for k in ('through','blind'):
  q=n[k+'_hole'];p=cq.Vector(q['x'],q['y'],height(q['x'],sl,hh));radius=q['diameter']/2
  direction=inside if mutation!='blind_vertical' or k!='blind' else cq.Vector(0,0,-1)
  depth=100 if k=='through' else q['depth']
  tool=cq.Solid.makeCylinder(radius,depth+1,p-direction,direction)
  if k=='blind':
   tip=radius/math.tan(math.radians(q['cone_included_angle']/2));cone=cq.Solid.makeCone(radius,0,tip,p+direction*depth,direction);tool=tool.fuse(cone)
  s=s.cut(tool)
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 theta=math.radians(20);normal=(-math.sin(theta),0,math.cos(theta));u=(math.cos(theta),0,math.sin(theta))
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,20,-1,(1,0,0)),hlr(s,normal,u)
if __name__=='__main__':model(ROOT/'SPURV-0157.step')
