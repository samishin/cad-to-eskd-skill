"""Civilian measurement housing with orthogonal milled pockets; nominal geometry only."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);L,W,H=r['block'];a=r['top_pocket'];b=r['front_pocket'];s=r['seat'];f=r['front_bore'];t=r['top_bore']
    if mutation=='pocket_shift':a['x']=[13,66]
    if mutation=='side_depth':b['floor_y']=15
    if mutation=='corner_radius':a['corner_radius']=4
    if mutation=='seat_shift':s['center_xy'][0]+=.5
    if mutation=='front_axis':f['center_xz'][1]+=.5
    if mutation=='top_axis':t['center_xy'][1]+=.5
    if mutation=='top_depth':t['depth']+=1
    if mutation=='chamfer':s['bottom_chamfer']=.8
    block=cq.Solid.makeBox(L,W,H)
    x0,x1=a['x'];y0,y1=a['y'];z0=a['floor_z']
    p=cq.Workplane("XY").box(x1-x0,y1-y0,H-z0+1,centered=(True,True,False)).edges("|Z").fillet(a['corner_radius']).val().translate(cq.Vector((x0+x1)/2,(y0+y1)/2,z0))
    x0,x1=b['x'];z0,z1=b['z'];y0=b['floor_y']
    p2=cq.Workplane("XY").box(x1-x0,y0+1,z1-z0,centered=(True,False,True)).edges("|Y").fillet(b['corner_radius']).val().translate(cq.Vector((x0+x1)/2,-1,(z0+z1)/2))
    block=block.cut(p).cut(p2)
    x,y=s['center_xy'];rr=s['diameter']/2;k=s['bottom_chamfer']
    block=block.cut(cq.Solid.makeCylinder(rr,H+2,cq.Vector(x,y,-1))).cut(cq.Solid.makeCone(rr+k,rr,k,cq.Vector(x,y,0)))
    for v,rad,dep,di in [(cq.Vector(f['center_xz'][0],b['floor_y'],f['center_xz'][1]),f['diameter']/2,f['depth'],cq.Vector(0,1,0)),(cq.Vector(t['center_xy'][0],t['center_xy'][1],H),t['diameter']/2,t['depth'],cq.Vector(0,0,-1))]:
        cone=rad/math.tan(math.radians(59))
        block=block.cut(cq.Solid.makeCylinder(rad,dep+1,v-di,di)).cut(cq.Solid.makeCone(rad,0,cone,v+di*dep,di))
    block=block.clean();assert block.isValid() and len(block.Solids())==1
    cq.exporters.export(block,str(path));return block
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,32,-1,(1,0,0)),cut_projection(s,0,82,-1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0068.step')
