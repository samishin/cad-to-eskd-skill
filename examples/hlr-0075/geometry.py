"""Civil measuring fixture flange nut, authored educational nominal shape."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);f=r['flange'];h=r['hex'];t=r['thread'];a=r['relief'];m=r['mounts']
    if mutation=='hex_rotate':h['vertex_angle_deg']=5
    if mutation=='hex_width':h['across_flats']+=.5
    if mutation=='flange_height':f['height']+=.5
    if mutation=='pilot':t['pilot']+=.4
    if mutation=='relief_depth':a['depth']+=.5
    if mutation=='entry_chamfer':t['entry_chamfer']+=.2
    if mutation=='exit_chamfer':a['exit_chamfer']+=.2
    if mutation=='hole_angle':m['centers_polar_deg'][1]+=5
    if mutation=='hole_radius':m['pitch_diameter']+=.5
    total=h['height_total'];base=f['height'];cr=h['across_flats']/math.sqrt(3);rot=h['vertex_angle_deg']
    p=[cq.Vector(cr*math.cos(math.radians(rot+k*60)),cr*math.sin(math.radians(rot+k*60)),base) for k in range(6)]
    w=cq.Wire.makePolygon(p+[p[0]])
    nut=cq.Solid.makeCylinder(f['diameter']/2,base).fuse(cq.Solid.extrudeLinear(w,[],cq.Vector(0,0,total-base)))
    rad=t['pilot']/2;k=t['entry_chamfer'];rc=a['diameter']/2;j=a['exit_chamfer']
    nut=nut.cut(cq.Solid.makeCylinder(rad,total+2,cq.Vector(0,0,-1)))
    nut=nut.cut(cq.Solid.makeCylinder(rc,a['depth']+1,cq.Vector(0,0,-1)))
    nut=nut.cut(cq.Solid.makeCone(rad,rad+k,k,cq.Vector(0,0,total-k)))
    nut=nut.cut(cq.Solid.makeCone(rc+j,rc,j,cq.Vector(0,0,0)))
    for phi in m['centers_polar_deg']:
        x,y=[m['pitch_diameter']/2*g(math.radians(phi)) for g in (math.cos,math.sin)]
        nut=nut.cut(cq.Solid.makeCylinder(m['diameter']/2,base+2,cq.Vector(x,y,-1)))
    nut=nut.clean();assert nut.isValid() and len(nut.Solids())==1
    cq.exporters.export(nut,str(path));return nut
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0075.step')
