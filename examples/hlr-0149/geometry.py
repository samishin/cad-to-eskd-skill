"""One educational guide plate: sloping top channel and opposite stepped side groove."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
V=cq.Vector
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t=r['inclined_slot'];g=r['side_stepped_groove'];h=r['holes']
    if mutation=='top_shift':t['closed_end_center_xy'][1]+=.5
    if mutation=='top_angle':t['azimuth_from_x_deg']+=2
    if mutation=='top_depth':t['floor_depth_at_center_mm']+=.5
    if mutation=='top_slope':t['floor_slope_down_deg']+=1
    if mutation=='top_reverse_slope':t['floor_slope_down_deg']*=-1
    if mutation=='top_radius':t['closed_end_radius_mm']+=.3;t['width_mm']+=.6
    if mutation=='side_outer_depth':g['outer_depth_from_y0_mm']+=.5
    if mutation=='side_inner_depth':g['inner_depth_from_y0_mm']+=.5
    if mutation=='side_center_x':g['closed_end_center_xz'][0]+=.5
    if mutation=='side_center_z':g['closed_end_center_xz'][1]+=.5
    if mutation=='side_inner_radius':g['inner_radius_mm']+=.3;g['inner_width_mm']+=.6
    if mutation=='side_outer_radius':g['outer_radius_mm']+=.3;g['outer_width_mm']+=.6
    if mutation=='hole_shift':h[1]['xy'][0]+=.5
    if mutation=='hole_dia':h[0]['diameter_mm']+=.4
    s=cq.Solid.makeBox(*r['blank_mm'])
    x,y=t['closed_end_center_xy'];rr=t['closed_end_radius_mm'];ang=math.radians(t['azimuth_from_x_deg']);u=V(math.cos(ang),math.sin(ang),0);v=V(-u.y,u.x,0);base=V(x,y,0)
    # D-shaped slot open at right; first half-circle is actual cylindrical wall.
    extend=55 if mutation=='top_closed_exit' else 90
    pts=[base+ss*u+vv*v for ss,vv in ((0,-rr),(extend,-rr),(extend,rr),(0,rr))]
    cap=cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts+[pts[0]]),[],V(0,0,26)).fuse(cq.Solid.makeCylinder(rr,26,base))
    a=math.tan(math.radians(t['floor_slope_down_deg']));z=24-t['floor_depth_at_center_mm']
    # Exact inclined planar clipping tool, not stepped approximation.
    pp=[base+ss*u-20*v+V(0,0,zz) for ss,zz in ((-10,z+10*a),(95,z-95*a),(95,28),(-10,28))]
    wedge=cq.Solid.extrudeLinear(cq.Wire.makePolygon(pp+[pp[0]]),[],40*v)
    s=s.cut(cap.intersect(wedge).clean())
    gx,gz=g['closed_end_center_xz']
    for rr,dep in ((g['outer_radius_mm'],g['outer_depth_from_y0_mm']),(g['inner_radius_mm'],g['inner_depth_from_y0_mm'])):
        left=2 if mutation=='side_closed_exit' else -10
        box=cq.Solid.makeBox(gx-left,dep+1,2*rr,V(left,-1,gz-rr))
        cyl=cq.Solid.makeCylinder(rr,dep+1,V(gx,-1,gz),V(0,1,0))
        s=s.cut(box.fuse(cyl).clean())
    for i in h:
        x,y=i['xy'];s=s.cut(cq.Solid.makeCylinder(i['diameter_mm']/2,26,V(x,y,-1)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    rotated=s.rotate(V(0,0,0),V(0,0,1),10)
    y=35*math.sin(math.radians(10))+31*math.cos(math.radians(10))
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(rotated,1,y,-1,(1,0,0)),cut_projection(s,0,30,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0149.step')
