"""One-piece measuring V-block, an authored civilian educational fixture."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R)
    L,W,H=r['base'];p=r['prism'];g=r['v_groove'];rr=r['relief'];m=r['mounts']
    if mutation=='v_shift':g['apex_yz'][0]+=.5
    if mutation=='v_angle':g['included_angle_deg']=91
    if mutation=='v_depth':g['apex_yz'][1]+=.5
    if mutation=='relief_shift':rr['x']=[47,55]
    if mutation=='relief_depth':rr['bottom_z']+=.5
    if mutation=='mount_shift':m['centers_xy'][1][0]-=.6
    if mutation=='counterbore_reverse':m['reverse_last']=True
    if mutation=='counterbore_depth':m['counterbore_depth']+=.4
    a=cq.Solid.makeBox(L,W,H).fuse(cq.Solid.makeBox(L,p['y'][1]-p['y'][0],p['z'][1]-p['z'][0],cq.Vector(0,p['y'][0],p['z'][0])))
    # triangle profile in YZ, extrude along +X; the notch reaches outside both top and length.
    cy,cz=g['apex_yz'];zt=44;dy=(zt-cz)*math.tan(math.radians(g['included_angle_deg']/2))
    wire=cq.Wire.makePolygon([cq.Vector(-1,y,z) for y,z in [(cy,cz),(cy+dy,zt),(cy-dy,zt),(cy,cz)]])
    a=a.cut(cq.Solid.extrudeLinear(wire,[],cq.Vector(L+2,0,0)))
    a=a.cut(cq.Solid.makeBox(rr['x'][1]-rr['x'][0],p['y'][1]-p['y'][0]+2, p['z'][1]-rr['bottom_z']+1,cq.Vector(rr['x'][0],p['y'][0]-1,rr['bottom_z'])))
    for i,(x,y) in enumerate(m['centers_xy']):
        d=m['diameter']/2;k=m['exit_chamfer'];c=m['counterbore']/2;cd=m['counterbore_depth']
        rev=i==3 and m.get('reverse_last')
        a=a.cut(cq.Solid.makeCylinder(d,H+2,cq.Vector(x,y,-1)))
        a=a.cut(cq.Solid.makeCylinder(c,cd+1,cq.Vector(x,y,-1 if rev else H-cd)))
        a=a.cut(cq.Solid.makeCone(d+k,d,k,cq.Vector(x,y,0)) if not rev else cq.Solid.makeCone(d,d+k,k,cq.Vector(x,y,H-k)))
    a=a.clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path))
    return a
def views(s):
    return hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(0,1,0)),cut_projection(s,0,50,1,(0,1,0)),cut_projection(s,1,11,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0067.step')
