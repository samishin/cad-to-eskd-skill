"""Non-circular cam disk: two exact circular arcs and common external tangents."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);h=r['thickness'];c=r['contour'];p=r['pivot'];pin=r['pin'];a=r['auxiliary']
    if mutation=='major_radius':c['major_radius']+=.5
    if mutation=='radius_swap':c['minor_radius']+=.5
    if mutation=='arc_center':c['center_distance']+=.5
    if mutation=='pivot_shift':p['center'][0]+=.4
    if mutation=='pin_shift':pin['center'][1]+=.4
    if mutation=='pin_depth':pin['depth_top']+=.5
    if mutation=='aux_mirror':a['center'][1]*=-1
    if mutation=='counterbore_side':a['reverse']=True
    if mutation=='chamfer':p['chamfer_bottom']+=.2
    R1,R2,D=c['major_radius'],c['minor_radius'],c['center_distance']
    nx=(R1-R2)/D;ny=math.sqrt(1-nx*nx)
    A=(R1*nx,R1*ny);B=(D+R2*nx,R2*ny);C=(D+R2*nx,-R2*ny);E=(R1*nx,-R1*ny)
    v=lambda p:cq.Vector(*p,0)
    # Large left sweep goes through the leftmost point; small right sweep
    # goes through rightmost point. Exact circles, not spline interpolation.
    edges=[cq.Edge.makeLine(v(A),v(B)),cq.Edge.makeThreePointArc(v(B),v((D+R2,0)),v(C)),cq.Edge.makeLine(v(C),v(E)),cq.Edge.makeThreePointArc(v(E),v((-R1,0)),v(A))]
    wire=cq.Wire.assembleEdges(edges);solid=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,h))
    x,y=p['center'];rad=p['diameter']/2;k=p['chamfer_bottom']
    solid=solid.cut(cq.Solid.makeCylinder(rad,h+2,cq.Vector(x,y,-1)))
    solid=solid.cut(cq.Solid.makeCylinder(p['counterbore']/2,p['counterbore_depth_top']+1,cq.Vector(x,y,h-p['counterbore_depth_top'])))
    solid=solid.cut(cq.Solid.makeCone(rad+k,rad,k,cq.Vector(x,y,0)))
    x,y=pin['center'];solid=solid.cut(cq.Solid.makeCylinder(pin['diameter']/2,pin['depth_top']+1,cq.Vector(x,y,h-pin['depth_top'])))
    x,y=a['center'];solid=solid.cut(cq.Solid.makeCylinder(a['diameter']/2,h+2,cq.Vector(x,y,-1)))
    d=a['counterbore_depth_bottom'];solid=solid.cut(cq.Solid.makeCylinder(a['counterbore']/2,d+1,cq.Vector(x,y,h-d if a.get('reverse') else -1)))
    solid=solid.clean()
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,15,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0078.step')
