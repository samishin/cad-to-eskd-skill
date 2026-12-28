"""Actual civil cast support geometry; rib convention comes from declared roles."""
import math,json,copy,sys
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def components(r):
    b=r['base'];t=r['tube']
    base=cq.Solid.makeBox(*(b[k][1]-b[k][0] for k in ('x','y','z')),cq.Vector(*(b[k][0] for k in ('x','y','z'))))
    x0,x1=t['x'];y,z=t['axis_yz'];outer=t['outer_diameter']/2
    # Revolve exact axial external shape, including explicitly declared ends.
    c0=r['chamfers'][0]['outer_end'];c1=r['chamfers'][1]['outer_end']
    tube=cq.Workplane('XY').polyline([(x0,0),(x1,0),(x1,outer-c1),(x1-c1,outer),(x0+c0,outer),(x0,outer-c0)]).close().revolve(360,(0,0,0),(1,0,0)).val().translate(cq.Vector(0,y,z))
    ribs=[]
    for q in r['ribs']:
        pts=[cq.Vector(x,-q['thickness']/2,z) for x,z in q['xz']]
        w=cq.Wire.makePolygon(pts+[pts[0]])
        f=cq.Face.makeFromWires(w)
        ribs.append(cq.Solid.extrudeLinear(f.outerWire(),[],cq.Vector(0,q['thickness'],0)))
    return base,tube,ribs
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t=r['tube'];m=r['mounts'];rr=r['ribs'];c=r['counterbores']
    if mutation=='rib1_thickness':rr[0]['thickness']=8.5
    if mutation=='rib2_shift':rr[1]['xz']=[[x-.4,z] for x,z in rr[1]['xz']]
    if mutation=='rib1_slope':rr[0]['xz'][0][0]=7
    if mutation=='mount_y_shift':m['centers'][0][1]+=.5
    if mutation=='cb_side_swap':c[0]['depth'],c[1]['depth']=c[1]['depth'],c[0]['depth']
    if mutation=='axis_shift':t['axis_yz'][1]+=.5
    if mutation=='chamfer_missing':r['chamfers'][1]['outer_end']=.1
    base,tube,ribs=components(r);a=base.fuse(tube,*ribs)
    x0,x1=t['x'];y,z=t['axis_yz']
    a=a.cut(cq.Solid.makeCylinder(t['bore_diameter']/2,x1-x0+2,cq.Vector(x0-1,y,z),cq.Vector(1,0,0)))
    for q in c:
        left=q['side']=='left';ori=cq.Vector(1,0,0) if left else cq.Vector(-1,0,0)
        a=a.cut(cq.Solid.makeCylinder(q['diameter']/2,q['depth']+1,cq.Vector(x0-1 if left else x1+1,y,z),ori))
    for x,y in m['centers']:
        a=a.cut(cq.Solid.makeCylinder(m['diameter']/2,14,cq.Vector(x,y,-1)))
    a=a.clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path))
    return a
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,35,1,(0,1,0)),cut_projection(s,0,66,-1,(0,-1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0076.step')
