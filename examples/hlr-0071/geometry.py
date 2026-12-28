"""One solid inclined metrology fixture, real normal-to-plane blind seat."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def seat_basis(r=R):
    w=r['wedge'];b=r['seat'];ang=math.radians(w['angle_deg'])
    tangent=cq.Vector(math.cos(ang),0,math.sin(ang))
    outward=cq.Vector(-math.sin(ang),0,math.cos(ang))
    p=cq.Vector(w['x'][0],w['y'][0]+b['offset_from_wedge_front'],w['low_top_z'])+tangent*b['offset_along_plane']
    return p,tangent,outward

def make_model(path,mutation=None):
    r=copy.deepcopy(R);L,W,H=r['base'];w=r['wedge'];s=r['seat'];m=r['mounts'];b=r['cross_bore']
    if mutation=='slope':w['angle_deg']=29
    if mutation=='seat_shift':s['offset_along_plane']+=.5
    if mutation=='seat_y':s['offset_from_wedge_front']+=.4
    if mutation=='seat_depth':s['depth_from_top']+=.5
    if mutation=='counterbore_depth':s['counterbore_depth']+=.4
    if mutation=='mount_shift':m['centers'][0][1]+=.5
    if mutation=='cross_shift':b['center_xz'][0]+=.4
    if mutation=='chamfer':s['chamfer']+=.2
    x0,x1=w['x'];y0,y1=w['y'];z0=w['low_top_z'];z1=z0+(x1-x0)*math.tan(math.radians(w['angle_deg']))
    # Extrude along +Y from a planar polygon in XZ.
    wire=cq.Wire.makePolygon([cq.Vector(x0,y0,H),cq.Vector(x1,y0,H),cq.Vector(x1,y0,z1),cq.Vector(x0,y0,z0)],close=True)
    wedge=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,y1-y0,0))
    solid=cq.Solid.makeBox(L,W,H).fuse(wedge)
    p,t,n=seat_basis(r);inside=-n
    # Seat, coaxial counterbore and true entrance chamfer. Cylinders enter
    # one mm above the plane to avoid coincident Boolean boundaries.
    solid=solid.cut(cq.Solid.makeCylinder(s['diameter']/2,s['depth_from_top']+1,p+n,inside))
    solid=solid.cut(cq.Solid.makeCylinder(s['counterbore']/2,s['counterbore_depth']+1,p+n,inside))
    solid=solid.cut(cq.Solid.makeCone(s['counterbore']/2+s['chamfer'],s['counterbore']/2,s['chamfer'],p,inside))
    for x,y in m['centers']:
        solid=solid.cut(cq.Solid.makeCylinder(m['diameter']/2,H+2,cq.Vector(x,y,-1)))
    x,z=b['center_xz'];solid=solid.cut(cq.Solid.makeCylinder(b['diameter']/2,y1-y0+2,cq.Vector(x,y0-1,z),cq.Vector(0,1,0)))
    solid=solid.clean()
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid

def views(s):
    _,t,n=seat_basis()
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,35,-1,(1,0,0)),hlr(s,n.toTuple(),t.toTuple())
if __name__=='__main__':make_model(ROOT/'SPURV-0071.step')
