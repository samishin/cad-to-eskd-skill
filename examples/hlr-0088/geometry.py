"""Nominal civil guide housing; distinct full-length unequal steps and stopped obround groove."""
from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
 r=copy.deepcopy(R)
 if mutation=='step_swap':r['guide_steps'][0]['floor_z'],r['guide_steps'][2]['floor_z']=r['guide_steps'][2]['floor_z'],r['guide_steps'][0]['floor_z']
 if mutation=='step_boundary':r['guide_steps'][0]['y'][1]=19;r['guide_steps'][1]['y'][0]=19
 if mutation=='groove_shift':r['groove']['x']=[21,91]
 if mutation=='groove_y':r['groove']['y_center']=35
 if mutation=='groove_depth':r['groove']['floor_z']=15
 if mutation=='groove_open':r['groove']['x']=[-5,90]
 if mutation=='communicating_shift':r['communicating_bore']['center_xz'][0]=56
 if mutation=='communicating_blind':r['communicating_bore']['opening_y']=27
 if mutation=='blind_depth':r['blind_bore']['cyl_depth']=19
 if mutation=='blind_axis':r['blind_bore']['center_xz'][1]=12
 if mutation=='chamfer':r['blind_bore']['chamfer']=.8
 if mutation=='tip_angle':r['blind_bore']['drill_angle_deg']=120
 L,W,H=r['blank_xyz'];s=cq.Solid.makeBox(L,W,H)
 for st in r['guide_steps']:
  a,b=st['y'];z=st['floor_z'];s=s.cut(cq.Solid.makeBox(L+2,b-a,H-z+1,cq.Vector(-1,a,z)))
 g=r['groove'];a,b=g['x'];y=g['y_center'];rr=g['end_radius'];z=g['floor_z'];h=g['entry_z']-z
 ob=cq.Solid.makeBox(b-a-2*rr,2*rr,h+1,cq.Vector(a+rr,y-rr,z))
 for x in (a+rr,b-rr):ob=ob.fuse(cq.Solid.makeCylinder(rr,h+1,cq.Vector(x,y,z)))
 s=s.cut(ob.clean())
 for key in ('communicating_bore','blind_bore'):
  q=r[key];x,z=q['center_xz'];rr=q['diameter']/2;k=q['chamfer'];dep=q.get('cyl_depth',q.get('opening_y')+1 if 'opening_y' in q else 0)
  if mutation=='communicating_blind' and key=='communicating_bore':dep=27
  di=cq.Vector(0,1,0);s=s.cut(cq.Solid.makeCylinder(rr,dep+1,cq.Vector(x,-1,z),di)).cut(cq.Solid.makeCone(rr+k,rr,k,cq.Vector(x,0,z),di))
  if key=='blind_bore':s=s.cut(cq.Solid.makeCone(rr,0,rr/math.tan(math.radians(q['drill_angle_deg']/2)),cq.Vector(x,dep,z),di))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s

def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,34,-1,(1,0,0)),cut_projection(s,0,55,1,(0,1,0)),cut_projection(s,0,95,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0088.step')
