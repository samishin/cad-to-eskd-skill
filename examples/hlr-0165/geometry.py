"""One educational civilian shaped washer, actual D opening and distinct ears."""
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
def xy(s,v,a):
    a=math.radians(a);return s*math.cos(a)-v*math.sin(a),s*math.sin(a)+v*math.cos(a)
def prism(points,z0,z1):
    p=[V(x,y,z0) for x,y in points]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(p+[p[0]]),[],V(0,0,z1-z0))
def cyl(r,x,y,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);d=r['body'];ip=r['internal_profile'];a=r['ear1'];b=r['ear2'];n=r['radial_notch']
    if mutation=='outer_radius':d['outer_radius_mm']+=.4
    if mutation=='thickness':d['thickness_mm']+=.5
    if mutation=='D_radius':ip['circle_radius_mm']+=.4
    if mutation=='D_flat':ip['flat_x_mm']+=.4
    if mutation=='D_rotation':ip['orientation']='rotated'
    if mutation=='ear1_radius':a['end_radius_mm']+=.4;a['width_mm']+=.8
    if mutation=='ear1_x':a['end_center_radial_mm']+=.5;a['hole_center_radial_mm']+=.5
    if mutation=='ear1_step':a['step_x_mm']+=.5
    if mutation=='ear1_thickness':a['step_thickness_mm']+=.5
    if mutation=='ear1_hole':a['hole_diameter_mm']+=.4
    if mutation=='ear2_angle':b['direction_deg']+=3
    if mutation=='ear2_width':b['end_width_mm']+=.4
    if mutation=='ear2_hole_shift':b['hole_radial_mm']+=.4
    if mutation=='notch_angle':n['direction_deg']+=3
    if mutation=='notch_depth':n['center_radial_mm']+=.5
    if mutation=='notch_radius':n['radius_mm']+=.3;n['width_mm']+=.6
    h=d['thickness_mm'];s=cyl(d['outer_radius_mm'],0,0,0,h)
    e=a['end_center_radial_mm'];rr=a['end_radius_mm']
    s=s.fuse(prism([(20,-rr),(e,-rr),(e,rr),(20,rr)],0,h).fuse(cyl(rr,e,0,0,h)))
    p=b['direction_deg'];s=s.fuse(prism([xy(x,y,p) for x,y in ((b['base_radial_mm'],-b['base_width_mm']/2),(b['end_radial_mm'],-b['end_width_mm']/2),(b['end_radial_mm'],b['end_width_mm']/2),(b['base_radial_mm'],b['base_width_mm']/2))],0,h))
    # True D opening: cylindrical cut with a real planar flat.
    tool=cyl(ip['circle_radius_mm'],0,0,-1,h+1).intersect(cq.Solid.makeBox(ip['flat_x_mm']+30,60,h+2,V(-30,-30,-1)))
    if ip['orientation']=='rotated':tool=tool.rotate(V(0,0,0),V(0,0,1),10)
    s=s.cut(tool)
    p=n['direction_deg'];q=n['center_radial_mm'];rr=n['radius_mm'];x,y=xy(q,0,p)
    s=s.cut(prism([xy(t,v,p) for t,v in ((q,-rr),(40,-rr),(40,rr),(q,rr))],-1,h+1).fuse(cyl(rr,x,y,-1,h+1)))
    s=s.cut(cq.Solid.makeBox(30,40,h-a['step_thickness_mm']+1,V(a['step_x_mm'],-20,a['step_thickness_mm'])))
    s=s.cut(cyl(a['hole_diameter_mm']/2,a['hole_center_radial_mm'],0,-1,h+1))
    x,y=xy(b['hole_radial_mm'],0,b['direction_deg']);s=s.cut(cyl(b['hole_diameter_mm']/2,x,y,-1,h+1))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    rotated=s.rotate(V(0,0,0),V(0,0,1),-130)
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(rotated,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0165.step')
