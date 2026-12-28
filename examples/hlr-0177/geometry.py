from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def radial(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':64,'outer_radius':33,'inner_radius':19}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('groove','x0',23),('groove','x1',36),('groove','radius',23),('groove','start_angle',42),('groove','end_angle',108),('left_hole','y',25),('left_hole','z',9),('left_hole','diameter',6),('left_hole','depth',9),('right_hole','y',-23),('right_hole','z',14),('right_hole','diameter',7),('right_hole','depth',11)]:
  if mutation==group+'_'+k:n[group][k]=v
 L,ro,ri=[n[k] for k in ('length','outer_radius','inner_radius')]
 s=cq.Workplane('YZ').moveTo(ro,0).threePointArc((0,ro),(-ro,0)).lineTo(-ri,0).threePointArc((0,ri),(ri,0)).close().extrude(L).val()
 q=n['groove'];a,b=q['start_angle'],q['end_angle'];rr=q['radius'];mid=(a+b)/2
 # Local annular-sector recess in the working surface only: actual arc walls + flat end and radial sides.
 tool=cq.Workplane('YZ',origin=(q['x0'],0,0)).moveTo(*radial(ri-.1,a)).lineTo(*radial(rr,a)).threePointArc(radial(rr,mid),radial(rr,b)).lineTo(*radial(ri-.1,b)).threePointArc(radial(ri-.1,mid),radial(ri-.1,a)).close().extrude(q['x1']-q['x0']).val()
 s=s.cut(tool)
 for side in ('left_hole','right_hole'):
  h=n[side];x,dx=(-1,1) if side=='left_hole' else (L+1,-1)
  s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,h['depth']+1,cq.Vector(x,h['y'],h['z']),cq.Vector(dx,0,0)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,0,28,1,(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,24,-1,(1,0,0)),cut_projection(s,1,-22,-1,(1,0,0)),hlr(s,(0,0,-1),(1,0,0)))
if __name__=='__main__':model(ROOT/'SPURV-0177.step')
