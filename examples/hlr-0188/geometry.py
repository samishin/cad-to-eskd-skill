"""Civilian educational stepped pin, actual square through hole and open-end slot."""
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
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);xx=r['axial_stations_mm'];rr=r['radii_mm'];sq=r['square_hole'];sl=r['slot'];mirror=1
    if mutation=='head_radius':rr[0]+=.4
    if mutation=='head_length':xx[1]+=.4
    if mutation=='shoulder_radius':rr[1]+=.4
    if mutation=='groove_radius':rr[3]+=.4
    if mutation=='groove_shift':xx[3]+=.5;xx[4]+=.5
    if mutation=='groove_width':xx[4]+=.4
    if mutation=='collar_radius':rr[5]+=.4
    if mutation=='collar_length':xx[5]+=.4
    if mutation=='hole_side':sq['side_mm']+=.4
    if mutation=='hole_x':sq['center_xz_mm'][0]+=.5
    if mutation=='hole_z':sq['center_xz_mm'][1]+=.4
    if mutation=='hole_angle':sq['rotation_deg']+=5
    if mutation=='hole_mirror':sq['rotation_deg']=-sq['rotation_deg']
    if mutation=='slot_width':sl['width_mm']+=.4
    if mutation=='slot_start':sl['round_end_center_x_mm']+=.4
    if mutation=='slot_floor':sl['floor_z_mm']-=.4
    if mutation=='slot_offset':sl['center_y_mm']+=.4
    if mutation=='slot_mirror':mirror=-1
    s=cyl(rr[0],xx[0],xx[1])
    for i in range(1,len(rr)):s=s.fuse(cyl(rr[i],xx[i],xx[i+1]))
    a=sq['side_mm']/2;phi=math.radians(sq['rotation_deg']);co,si=math.cos(phi),math.sin(phi);x0,z0=sq['center_xz_mm']
    pts=[V(x0+co*x-si*z,-30,z0+si*x+co*z) for x,z in ((-a,-a),(a,-a),(a,a),(-a,a))]
    w=cq.Wire.makePolygon(pts,close=True);h=cq.Solid.extrudeLinear(w,[],V(0,60,0));s=s.cut(h)
    x=sl['round_end_center_x_mm'];y=sl['center_y_mm'];z=sl['floor_z_mm'];w=sl['width_mm'];lo=z if mirror>0 else -20;dh=20-z
    channel=cq.Solid.makeBox(81-x,w,dh,V(x,y-w/2,lo)).fuse(cq.Solid.makeCylinder(w/2,dh,V(x,y,lo)))
    s=s.cut(channel).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0188.step')
