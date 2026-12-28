"""Civilian split measuring-fixture sleeve, two alternating end-open rounded slot groups; no mechanical design calculations."""
from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def slot_tool(angle,w,L,H,which,outer):
 a=math.radians(angle);n=cq.Vector(math.cos(a),math.sin(a),0);x=cq.Vector(-math.sin(a),math.cos(a),0);plane=cq.Plane(origin=cq.Vector(0,0,0),xDir=x,normal=n);r=w/2
 if which=='A':
  z=H-L+r;wp=cq.Workplane(plane).moveTo(-r,H+1).lineTo(-r,z).threePointArc((0,z-r),(r,z)).lineTo(r,H+1).close()
 else:
  z=L-r;wp=cq.Workplane(plane).moveTo(-r,-1).lineTo(-r,z).threePointArc((0,z+r),(r,z)).lineTo(r,-1).close()
 return wp.extrude(outer+2).val()
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'outer_bottom':('outer_bottom_radius',17),'outer_top':('outer_top_radius',25),'height':('height',61),'bore':('bore_radius',11),'chamfer':('bore_chamfer',0.7),'A_width':('group_A_width',3),'A_length':('group_A_length',41),'B_width':('group_B_width',3.5),'B_length':('group_B_length',37),'A_angle1':('group_A_angles',[5,120,240]),'A_angle2':('group_A_angles',[0,125,240]),'A_angle3':('group_A_angles',[0,120,245]),'B_angle1':('group_B_angles',[65,180,300]),'B_angle2':('group_B_angles',[60,185,300]),'B_angle3':('group_B_angles',[60,180,305]),'swap_groups':('group_A_angles',[60,120,240]),'missing_A':('group_A_angles',[0,120]),'missing_B':('group_B_angles',[60,180]),'extra_A':('group_A_angles',[0,90,120,240])}
 if mutation in m:k,v=m[mutation];r[k]=v
 rb,rt,H,b,ch=(r[k] for k in ('outer_bottom_radius','outer_top_radius','height','bore_radius','bore_chamfer'));s=cq.Solid.makeCone(rb,rt,H).cut(cq.Solid.makeCylinder(b,H+2,cq.Vector(0,0,-1))).cut(cq.Solid.makeCone(b+ch,b,ch,cq.Vector(0,0,0))).cut(cq.Solid.makeCone(b+ch,b,ch,cq.Vector(0,0,H),cq.Vector(0,0,-1)))
 for which in ('A','B'):
  for a in r[f'group_{which}_angles']:s=s.cut(slot_tool(a,r[f'group_{which}_width'],r[f'group_{which}_length'],H,which,max(rb,rt)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):
 # Front actual radial view from +X and additional perpendicular slot view from +60°; cut plane through both opposed slots.
 a=math.radians(60);n=(math.cos(a),math.sin(a),0);tx=(-math.sin(a),math.cos(a),0);b=s.rotate((0,0,0),(0,0,1),-60)
 return hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(0,1,0)),hlr(s,(0,0,-1),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(b,1,0,-1,(1,0,0)),hlr(s,n,tx)
if __name__=='__main__':model(ROOT/'SPURV-0128.step')
