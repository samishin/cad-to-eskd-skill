from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def body(l,w,h,z,rc,rb):
 # Constant-offset shells: first vertical cylindrical rounding, then bottom edge round blend.
 return cq.Workplane("XY").box(l,w,h,centered=(True,True,False)).translate((0,0,z)).edges("|Z").fillet(rc).edges("<Z").fillet(rb).val()
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':102,'width':72,'height':29,'thickness':2.2,'outer_corner_radius':13,'inner_bottom_radius':4.5}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('notch','x',-8),('notch','width',13),('notch','depth',9),('side_hole','x',23),('side_hole','z',18),('side_hole','diameter',7)]:
  if mutation==group+'_'+k:n[group][k]=v
 for i in range(2):
  for k in ('x','y','diameter'):
   if mutation==f'bottom{i+1}_{k}':n['bottom_holes'][i][k]+=1
 l,w,h,t,rc,rb=[n[k] for k in ('length','width','height','thickness','outer_corner_radius','inner_bottom_radius')]
 s=body(l,w,h,0,rc,rb+t).cut(body(l-2*t,w-2*t,h-t+2,t,rc-t,rb))
 q=n['notch'];tool=cq.Solid.makeBox(q['width'],t+2,q['depth']+1,cq.Vector(q['x']-q['width']/2,w/2-t-1,h-q['depth']));s=s.cut(tool)
 for q in n['bottom_holes']:s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,t+2,cq.Vector(q['x'],q['y'],-1)))
 q=n['side_hole'];s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,t+2,cq.Vector(q['x'],-w/2-1,q['z']),cq.Vector(0,1,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,-9,1,(0,1,0)),cut_projection(s,1,-10,-1,(1,0,0)),hlr(s,(0,1,0),(-1,0,0)),hlr(s,(0,0,-1),(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0191.step')
