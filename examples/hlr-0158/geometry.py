"""One educational eccentric bushing, separate axial slots and bore steps."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'spurv-wave-candidate-133'/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file() and (p/'roughness_symbol.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
V=cq.Vector
def yz(r,p):return r*math.cos(math.radians(p)),r*math.sin(math.radians(p))
def cyl(r,x0,x1,y=0,z=0):return cq.Solid.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['outer'];b=r['bore'];slots=r['slots']
    if mutation=='outer_dia':o['diameter_mm']+=.4
    if mutation=='length':o['length_mm']+=.5
    if mutation=='chamfer':o['left_outer_chamfer_mm']+=.3
    if mutation=='bore_e':b['eccentricity_mm']+=.4
    if mutation=='bore_phi':b['azimuth_y_to_z_deg']+=4
    if mutation=='bore_mirror':b['azimuth_y_to_z_deg']*=-1
    if mutation=='bore_dia':b['through_diameter_mm']+=.4
    if mutation=='left_depth':b['left_depth_mm']+=.5
    if mutation=='right_depth':b['right_depth_mm']+=.5
    if mutation=='slot1_phi':slots[0]['azimuth_y_to_z_deg']+=4
    if mutation=='slot2_phi':slots[1]['azimuth_y_to_z_deg']+=4
    if mutation=='slot1_shift':slots[0]['x_start_mm']+=.5;slots[0]['x_end_mm']+=.5
    if mutation=='slot2_closed':slots[1]['x_end_mm']-=1
    if mutation=='slot1_width':slots[0]['width_mm']+=.4
    if mutation=='slot2_floor':slots[1]['floor_radial_mm']+=.4
    rr=o['diameter_mm']/2;L=o['length_mm'];ch=o['left_outer_chamfer_mm']
    s=cq.Solid.makeCone(rr-ch,rr,ch,V(0,0,0),V(1,0,0)).fuse(cyl(rr,ch,L))
    y,z=yz(b['eccentricity_mm'],b['azimuth_y_to_z_deg'])
    for rad,x0,x1 in ((b['through_diameter_mm']/2,-1,L+1),(b['left_counterbore_diameter_mm']/2,-1,b['left_depth_mm']),(b['right_counterbore_diameter_mm']/2,L-b['right_depth_mm'],L+1)):
        s=s.cut(cyl(rad,x0,x1,y,z))
    for k in slots:
        a=k['azimuth_y_to_z_deg'];u=V(0,*yz(1,a));v=V(0,*yz(1,a+90));x0=k['x_start_mm'];x1=k['x_end_mm']+(1 if k['x_end_mm']==64 else 0);w=k['width_mm']/2;f=k['floor_radial_mm']
        pp=[V(x0,0,0)+p*u+q*v for p,q in ((f,-w),(32,-w),(32,w),(f,w))]
        tool=cq.Solid.extrudeLinear(cq.Wire.makePolygon(pp+[pp[0]]),[],V(x1-x0,0,0))
        s=s.cut(tool)
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    rotated=s.rotate(V(0,0,0),V(1,0,0),-25)
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,0,27,1,(0,1,0)),cut_projection(s,0,54,1,(0,1,0)),cut_projection(rotated,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0158.step')
