"""One educational shaft, civilian hand-operated instrument."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def direction(a,p):
    a,p=map(math.radians,(a,p));return cq.Vector(math.sin(a),math.cos(a)*math.cos(p),math.cos(a)*math.sin(p))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);xx=r['axial_mm'];h=r['hex'];d=r['round_diameters_mm'];b=r['oblique_bore'];t=r['open_slot']
    if mutation=='hex_flats':h['across_flats_mm']+=.3
    if mutation=='hex_phase':h['vertex_phase_deg']+=5
    if mutation=='shaft_dia':d[1]+=.3
    if mutation=='shoulder':xx[2]+=.5
    if mutation=='bore_phi':b['azimuth_y_to_z_deg']+=4
    if mutation=='bore_inclination':b['inclination_from_transverse_deg']+=3
    if mutation=='bore_mirror':b['azimuth_y_to_z_deg']*=-1
    if mutation=='bore_shift':b['axis_center_x_mm']+=.6
    if mutation=='bore_dia':b['diameter_mm']+=.4
    if mutation=='slot_width':t['width_along_y_mm']+=.4
    if mutation=='slot_floor':t['floor_z_mm']+=.3
    if mutation=='slot_start':t['start_x_mm']+=.5
    rr=h['across_flats_mm']/math.sqrt(3);ph=h['vertex_phase_deg']
    points=[cq.Vector(0,rr*math.cos(math.radians(ph+i*60)),rr*math.sin(math.radians(ph+i*60))) for i in range(6)]
    s=cq.Solid.extrudeLinear(cq.Wire.makePolygon(points+[points[0]]),[],cq.Vector(xx[1],0,0))
    for i,di in enumerate(d,1):
        s=s.fuse(cq.Solid.makeCylinder(di/2,xx[i+1]-xx[i],cq.Vector(xx[i],0,0),cq.Vector(1,0,0)))
    s=s.clean();n=direction(b['inclination_from_transverse_deg'],b['azimuth_y_to_z_deg']);pt=cq.Vector(b['axis_center_x_mm'],.5 if mutation=='bore_offaxis' else 0,0)
    s=s.cut(cq.Solid.makeCylinder(b['diameter_mm']/2,50,pt-n*25,n))
    x0=t['start_x_mm'];z=t['floor_z_mm'];w=t['width_along_y_mm']
    tool=cq.Solid.makeBox(t['end_x_mm']-x0+1,w,12,cq.Vector(x0,-w/2,z))
    if mutation=='slot_phase':tool=tool.rotate(cq.Vector(0,0,0),cq.Vector(1,0,0),5)
    s=s.cut(tool).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    rotated=s.rotate(cq.Vector(0,0,0),cq.Vector(1,0,0),-35)
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(rotated,2,0,1,(1,0,0)),cut_projection(s,0,86,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0145.step')
