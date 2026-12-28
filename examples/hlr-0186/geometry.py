from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def polar(x,y,r,a):a=math.radians(a);return (x+r*math.cos(a),y+r*math.sin(a))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for g,k,v in [('base','half_straight',25),('base','end_radius',33),('base','thickness',13),('boss','x',15),('boss','y',-2),('boss','radius',24),('boss','height',15),('bore','radius',11),('bore','counterbore_radius',15),('bore','counterbore_depth',6),('groove','r_inner',15.5),('groove','r_outer',21),('groove','start_angle',37),('groove','sweep',92),('groove','depth',3),('slot','x',-36),('slot','y',3),('slot','length',17),('slot','width',7)]:
  if mutation==g+'_'+k:n[g][k]=v
 for i in range(3):
  for k,v in [('x',1),('y',1),('diameter',1)]:
   if mutation==f'hole{i+1}_{k}':n['holes'][i][k]+=v
 q=n['base'];l,r,t=q['half_straight'],q['end_radius'],q['thickness']
 s=cq.Workplane('XY').moveTo(-l,-r).lineTo(l,-r).threePointArc((l+r,0),(l,r)).lineTo(-l,r).threePointArc((-l-r,0),(-l,-r)).close().extrude(t).val()
 q=n['boss'];x,y,rr,h=[q[k] for k in ('x','y','radius','height')]
 s=s.fuse(cq.Solid.makeCylinder(rr,h,cq.Vector(x,y,t))).clean();Z=t+h
 q=n['bore'];s=s.cut(cq.Solid.makeCylinder(q['radius'],Z+2,cq.Vector(x,y,-1)))
 s=s.cut(cq.Solid.makeCylinder(q['counterbore_radius'],q['counterbore_depth']+1,cq.Vector(x,y,Z-q['counterbore_depth'])))
 q=n['groove'];a,b=q['start_angle'],q['start_angle']+q['sweep'];ri,ro=q['r_inner'],q['r_outer'];mid=(a+b)/2
 p=lambda r,v:polar(x,y,r,v)
 tool=cq.Workplane('XY',origin=(0,0,Z-q['depth'])).moveTo(*p(ri,a)).lineTo(*p(ro,a)).threePointArc(p(ro,mid),p(ro,b)).lineTo(*p(ri,b)).threePointArc(p(ri,mid),p(ri,a)).close().extrude(q['depth']+1).val()
 s=s.cut(tool)
 for q in n['holes']:s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,t+2,cq.Vector(q['x'],q['y'],-1)))
 q=n['slot'];s=s.cut(cq.Workplane('XY',origin=(q['x'],q['y'],-1)).slot2D(q['length'],q['width']).extrude(t+2).val())
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,-3,-1,(1,0,0)),cut_projection(s,0,14,1,(0,1,0)),hlr(s,(0,0,-1),(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0186.step')
