"""One educational civilian support cover, no casting or structural approval."""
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
def prism(x0,x1,yz):
    pts=[V(x0,y,z) for y,z in yz]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts+[pts[0]]),[],V(x1-x0,0,0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b=r['base'];seats=r['seats'];w=r['wall'];ribs=r['ribs'];cut=r['notch'];h=r['holes']
    if mutation=='seat1_shift':seats[0]['x_start_mm']+=.5;seats[0]['x_end_mm']+=.5
    if mutation=='seat2_axis':seats[1]['axis_yz_mm'][0]+=.5
    if mutation=='seat1_radius':seats[0]['inner_radius_mm']+=.25
    if mutation=='seat2_radius':seats[1]['outer_radius_mm']+=.5
    if mutation=='seat2_length':seats[1]['x_end_mm']+=.5
    if mutation=='wall_lean':w['top_y']=[52.5,58.5]
    if mutation=='wall_height':w['z_max_mm']+=.5
    if mutation=='wall_fillet':w['outer_top_fillet_mm']+=.5
    if mutation=='rib_shift':ribs[0]['x_start_mm']+=.5;ribs[0]['x_end_mm']+=.5
    if mutation=='rib_height':ribs[1]['z_top_mm']+=.5
    if mutation=='notch_shift':cut['center_xy'][0]+=.5
    if mutation=='notch_radius':cut['radius_mm']+=.4;cut['width_mm']+=.8
    if mutation=='hole_shift':h[2]['xy'][0]+=.5
    if mutation=='hole_dia':h[1]['diameter_mm']+=.4
    s=cq.Solid.makeBox(110,18,8).fuse(cq.Solid.makeBox(110,18,8,V(0,42,0))).fuse(cq.Solid.makeBox(12,24,8,V(0,18,0)))
    for k in seats:
        x0,x1=k['x_start_mm'],k['x_end_mm'];y,z=k['axis_yz_mm'];ro,ri=k['outer_radius_mm'],k['inner_radius_mm']
        outer=cq.Solid.makeCylinder(ro,x1-x0,V(x0,y,z),V(1,0,0));inner=cq.Solid.makeCylinder(ri,x1-x0+2,V(x0-1,y,z),V(1,0,0))
        arch=outer.cut(inner).intersect(cq.Solid.makeBox(x1-x0+2,70,30,V(x0-1,-5,z)))
        s=s.fuse(arch)
    z0,z1=w['z_min_mm'],w['z_max_mm'];bl,br=w['bottom_y'];tl,tr=w['top_y'];x0,x1=w['x_start_mm'],w['x_end_mm']
    wall=prism(x0,x1,[(bl,z0),(br,z0),(tr,z1),(tl,z1)])
    edges=[e for e in wall.Edges() if abs(e.Center().y-tr)<1e-6 and abs(e.Center().z-z1)<1e-6]
    assert len(edges)==1;wall=wall.fillet(w['outer_top_fillet_mm'],edges)
    s=s.fuse(wall)
    for k in ribs:
        z=k['z_top_mm'];y=br+(tr-br)*(z-z0)/(z1-z0)
        s=s.fuse(prism(k['x_start_mm'],k['x_end_mm'],[(br,z0),(60,z0),(y,z)]))
    x,y=cut['center_xy'];rr=cut['radius_mm'];s=s.cut(cq.Solid.makeBox(2*rr,65-y,10,V(x-rr,y,-1)).fuse(cq.Solid.makeCylinder(rr,10,V(x,y,-1))))
    for k in h:s=s.cut(cq.Solid.makeCylinder(k['diameter_mm']/2,10,V(*k['xy'],-1)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,27,1,(0,1,0)),cut_projection(s,0,85,1,(0,1,0)),cut_projection(s,0,47,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0155.step')
