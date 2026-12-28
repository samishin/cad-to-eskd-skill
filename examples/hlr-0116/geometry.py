"""Civilian conical adapter bush, two unequal radial end slots and independent noncentral blind bore."""
from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'flange_radius':('flange_radius',33),'flange_height':('flange_height',9),'cone_bottom':('cone_bottom_radius',31),'cone_top':('cone_top_radius',21),'height':('height',49),'bore_bottom':('bore_bottom_radius',10),'bore_top':('bore_top_radius',14),'bore_step':('bore_step_z',33),'center_chamfer':('center_chamfer',1.2),'slot1_angle':('slot1_angle_deg',5),'slot1_r':('slot1_inner_r',25),'slot1_w':('slot1_width',7),'slot1_depth':('slot1_depth',7),'slot2_angle':('slot2_angle_deg',125),'slot2_r':('slot2_inner_r',27),'slot2_w':('slot2_width',6),'slot2_depth':('slot2_depth',6),'hole_x':('hole_x',17),'hole_y':('hole_y',6),'hole_dia':('hole_dia',3.6),'hole_depth':('hole_depth',9),'hole_chamfer':('hole_chamfer',.6)}
 if mutation in m:k,v=m[mutation];r[k]=v
 B,h,rb,rt,H,b1,b2,step,ch=(r[k] for k in ('flange_radius','flange_height','cone_bottom_radius','cone_top_radius','height','bore_bottom_radius','bore_top_radius','bore_step_z','center_chamfer'))
 C=lambda rad,h,x=0,y=0,z=0:cq.Solid.makeCylinder(rad,h,cq.Vector(x,y,z))
 s=C(B,h).fuse(cq.Solid.makeCone(rb,rt,H-h,cq.Vector(0,0,h))).cut(C(b1,H+2,z=-1)).cut(C(b2,H-step+1,z=step))
 s=s.cut(cq.Solid.makeCone(b1+ch,b1,ch,cq.Vector(0,0,0))).cut(cq.Solid.makeCone(b2+ch,b2,ch,cq.Vector(0,0,H),cq.Vector(0,0,-1)))
 for j in (1,2):
  a,x,w,d=(r[f'slot{j}_{k}'] for k in ('angle_deg','inner_r','width','depth'));tool=cq.Solid.makeBox(B+2-x,w,d+1,cq.Vector(x,-w/2,-1)).rotate((0,0,0),(0,0,1),a);s=s.cut(tool)
 x,y,d,depth,ch=(r[k] for k in ('hole_x','hole_y','hole_dia','hole_depth','hole_chamfer'));n=cq.Vector(0,0,-1);p=cq.Vector(x,y,H);s=s.cut(cq.Solid.makeCylinder(d/2,depth,p,n)).cut(cq.Solid.makeCone(d/2+ch,d/2,ch,p,n)).clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):
 # C section in genuine radial plane of slot2. Rotate the actual B-Rep, then intersect/retain half; no hand redrawing.
 c=s.rotate((0,0,0),(0,0,1),-120)
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,5,-1,(1,0,0)),cut_projection(c,1,0,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0116.step')
