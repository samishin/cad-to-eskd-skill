"""Civilian machine fixture T-slot nut, nominal solid (symbolic thread)."""
from pathlib import Path
import json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'length':('length',45),'width':('base_width',27),'height':('base_height',9),'upper_width':('upper_width',17),'upper_height':('upper_height',19),'step_length':('step_length',13),'step_height':('left_step_height',14),'hole_x':('hole_center_x',28),'hole_y':('hole_center_y',1),'hole_dia':('minor_diameter',9),'chamfer_x':('chamfer_x',4),'chamfer_z':('chamfer_z',3)}
 if mutation in m:k,v=m[mutation];r[k]=v
 L,W,H,w,h,s,a,x,y,d,cx,cz=(r[k] for k in ('length','base_width','base_height','upper_width','upper_height','left_step_height','step_length','hole_center_x','hole_center_y','minor_diameter','chamfer_x','chamfer_z'))
 base=cq.Solid.makeBox(L,W,H,cq.Vector(0,-W/2,0));top=cq.Solid.makeBox(L,w,h-H,cq.Vector(0,-w/2,H));part=base.fuse(top).cut(cq.Solid.makeBox(a,w+2,h-s,cq.Vector(0,-w/2-1,s)))
 # One unequal-end 3-by-2 triangular face only at lower right along Y; no symmetric assumption.
 wedge=cq.Workplane(cq.Plane(origin=cq.Vector(0,W/2+1,0),xDir=cq.Vector(1,0,0),normal=cq.Vector(0,-1,0))).polyline([(L-cx,0),(L,0),(L,cz)]).close().extrude(W+2).val();part=part.cut(wedge)
 part=part.cut(cq.Solid.makeCylinder(d/2,h+2,cq.Vector(x,y,-1))).clean();assert len(part.Solids())==1 and part.isValid();cq.exporters.export(part,str(path));return part

def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),hlr(s,(1,0,0),(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0100.step')
