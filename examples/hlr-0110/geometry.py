"""Civil educational lubrication adapter: independent ports and symbolic thread envelope."""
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
    r=copy.deepcopy(R);b,o=r['body'],r['bore'];ports=r['radial_ports']
    for label,obj,key in [
      ('head_diameter',b,'head_diameter_mm'),('head_length',b,'head_length_mm'),('overall',b,'overall_length_mm'),('thread_diameter',b,'thread_envelope_diameter_mm'),('thread_end',b,'thread_end_z_mm'),('relief_diameter',b,'relief_diameter_mm'),('relief_width',b,'relief_width_mm'),('tip_diameter',b,'tip_diameter_mm'),('edge_chamfer',b,'edge_chamfer_mm'),('bore',o,'diameter_mm'),('counterbore',o,'counterbore_diameter_mm'),('counter_depth',o,'counterbore_depth_mm'),('bore_chamfer',o,'entry_chamfer_mm'),('P1_diameter',ports[0],'diameter_mm'),('P1_z',ports[0],'z_mm'),('P2_diameter',ports[1],'diameter_mm'),('P2_z',ports[1],'z_mm')]:
        if mutation==label:obj[key]+=.3
    rh=b['head_diameter_mm']/2;h=b['head_length_mm'];L=b['overall_length_mm'];rt=b['thread_envelope_diameter_mm']/2;zt=b['thread_end_z_mm'];rg=b['relief_diameter_mm']/2;wg=b['relief_width_mm'];rp=b['tip_diameter_mm']/2;c=b['edge_chamfer_mm'];ri=o['diameter_mm']/2;rc=o['counterbore_diameter_mm']/2;d=o['counterbore_depth_mm'];bc=o['entry_chamfer_mm']
    p=[(rc+bc,0),(rh-c,0),(rh,c),(rh,h),(rt,h),(rt,zt),(rg,zt),(rg,zt+wg),(rp,zt+wg),(rp,L-c),(rp-c,L),(ri+bc,L),(ri,L-bc),(ri,d),(rc,d),(rc,bc)]
    solid=cq.Workplane('XZ').polyline(p).close().revolve(360,(0,0),(0,1)).val()
    for i,port in enumerate(ports):
        ang=0 if i==0 else math.pi/2
        if mutation=='P2_azimuth' and i==1:ang+=.15
        if mutation=='P2_opposite' and i==1:ang= -math.pi/2
        n=V(math.cos(ang),math.sin(ang),0);z=port['z_mm']
        if mutation=='P1_blind' and i==0:
            # opens outside but stops before the axial counterbore.
            tool=cq.Solid.makeCylinder(port['diameter_mm']/2,20,V(13,0,z),n)
        elif mutation=='P2_through_both' and i==1:
            tool=cq.Solid.makeCylinder(port['diameter_mm']/2,70,V(0,-35,z),n)
        else:tool=cq.Solid.makeCylinder(port['diameter_mm']/2,35,V(0,0,z),n)
        solid=solid.cut(tool).clean()
    if mutation=='shift':solid=solid.translate(V(0,0,.4))
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),cut_projection(s,2,46,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0110.step')
