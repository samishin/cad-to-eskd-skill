"""Civil educational annular sleeve, exact circular surfaces and one toroidal fillet."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts'
if not SCRIPTS.exists():SCRIPTS=ROOT.parents[2]/'cad-skill-user-work'/'scripts'
assert SCRIPTS.exists(),SCRIPTS
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,o=r['body'],r['bore'];g=r['outer_grooves'];i=r['inner_grooves']
    for label,obj,key in [
      ('od',b,'outer_diameter_mm'),('upper_od',b,'upper_diameter_mm'),('step',b,'step_z_mm'),('height',b,'width_mm'),('outer_ch',b,'end_chamfer_mm'),
      ('out1_z',g[0],'start_z_mm'),('out1_w',g[0],'width_mm'),('out1_d',g[0],'root_diameter_mm'),('fillet',g[0],'lower_corner_radius_mm'),('out2_z',g[1],'start_z_mm'),('out2_w',g[1],'width_mm'),('out2_d',g[1],'root_diameter_mm'),
      ('bore',o,'diameter_mm'),('bore_ch',o,'entry_chamfer_mm'),('counter',o,'upper_diameter_mm'),('counter_depth',o,'counterbore_depth_mm'),
      ('in1_z',i[0],'start_z_mm'),('in1_w',i[0],'width_mm'),('in1_d',i[0],'diameter_mm'),('in2_z',i[1],'start_z_mm'),('in2_w',i[1],'width_mm'),('in2_d',i[1],'diameter_mm')]:
        if mutation==label:obj[key]+=.3
    ro=b['outer_diameter_mm']/2;rt=b['upper_diameter_mm']/2;h=b['width_mm'];z=b['step_z_mm'];c=b['end_chamfer_mm'];ri=o['diameter_mm']/2;rc=o['upper_diameter_mm']/2;d=o['counterbore_depth_mm'];bc=o['entry_chamfer_mm']
    a=g[0]['start_z_mm'];w=g[0]['width_mm'];r0=g[0]['root_diameter_mm']/2;f=g[0]['lower_corner_radius_mm']
    w0=cq.Workplane('XZ').moveTo(ri+bc,0).lineTo(ro-c,0).lineTo(ro,c).lineTo(ro,a).lineTo(r0+f,a)
    if mutation=='fillet_bevel':w0=w0.lineTo(r0,a+f)
    else:w0=w0.threePointArc((r0+f-f/math.sqrt(2),a+f-f/math.sqrt(2)),(r0,a+f))
    w0=w0.lineTo(r0,a+w).lineTo(ro,a+w)
    a=g[1]['start_z_mm'];w=g[1]['width_mm'];r0=g[1]['root_diameter_mm']/2
    w0=w0.lineTo(ro,a).lineTo(r0,a).lineTo(r0,a+w).lineTo(ro,a+w).lineTo(ro,z).lineTo(rt,z).lineTo(rt,h-c).lineTo(rt-c,h).lineTo(rc+bc,h).lineTo(rc,h-bc).lineTo(rc,h-d).lineTo(ri,h-d)
    for gg in reversed(i):
        a=gg['start_z_mm'];w=gg['width_mm'];r0=gg['diameter_mm']/2
        w0=w0.lineTo(ri,a+w).lineTo(r0,a+w).lineTo(r0,a).lineTo(ri,a)
    solid=w0.lineTo(ri,bc).close().revolve(360,(0,0),(0,1)).val().clean()
    if mutation=='shift':solid=solid.translate(V(0,0,.4))
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0096.step')
