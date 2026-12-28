from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def radial(r,a):a=math.radians(a);return r*math.cos(a),r*math.sin(a)
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':101,'inner_radius':31,'thickness':2.3,'left_flange':19,'right_flange':25}.items():
  if mutation==k:n[k]=v
 if mutation=='radial1_x':n['radial_holes'][0][0]=34
 if mutation=='radial1_angle':n['radial_holes'][0][1]=40
 if mutation=='radial1_dia':n['radial_holes'][0][2]=6
 if mutation=='radial2_x':n['radial_holes'][1][0]=74
 if mutation=='radial2_angle':n['radial_holes'][1][1]=135
 if mutation=='radial2_dia':n['radial_holes'][1][2]=6
 if mutation=='right_hole_x':n['right_hole'][0]=22
 if mutation=='right_hole_z':n['right_hole'][1]=-12
 if mutation=='right_hole_dia':n['right_hole'][2]=6
 if mutation=='slot_x':n['left_slot'][0]=66
 if mutation=='slot_z':n['left_slot'][1]=-8
 if mutation=='slot_length':n['left_slot'][2]=18
 if mutation=='slot_width':n['left_slot'][3]=6
 if mutation=='notch_x':n['right_edge_notch'][0]=91
 if mutation=='notch_z':n['right_edge_notch'][1]=-16
 if mutation=='notch_left':n['right_edge_notch'][0]=0
 L,r,t,a,b=[n[k] for k in ('length','inner_radius','thickness','left_flange','right_flange')];o=r+t
 # exact half circular wall, with integral tangent straight flanges, one continuous wire.
 s=cq.Workplane('YZ').moveTo(o,-b).lineTo(o,0).threePointArc((0,o),(-o,0)).lineTo(-o,-a).lineTo(-r,-a).lineTo(-r,0).threePointArc((0,r),(r,0)).lineTo(r,-b).close().extrude(L).val()
 for x,ang,d in n['radial_holes']:
  y,z=radial(r-2,ang);dy,dz=radial(1,ang)
  s=s.cut(cq.Solid.makeCylinder(d/2,t+4,cq.Vector(x,y,z),cq.Vector(0,dy,dz)))
 x,z,d=n['right_hole'];s=s.cut(cq.Solid.makeCylinder(d/2,t+2,cq.Vector(x,r-1,z),cq.Vector(0,1,0)))
 x,z,l,d=n['left_slot'];tool=cq.Workplane(cq.Plane(origin=cq.Vector(x,-o-1,z),xDir=cq.Vector(1,0,0),normal=cq.Vector(0,1,0))).slot2D(l,d).extrude(t+2).val();s=s.cut(tool)
 x,z,l,h=n['right_edge_notch'];s=s.cut(cq.Solid.makeBox(L-x+1 if x else l,t+2,b+z+1,cq.Vector(x,r-1,-b-1)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,32,1,(0,1,0)),cut_projection(s,0,72,1,(0,1,0)),hlr(s,(0,1,0),(-1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0153.step')
