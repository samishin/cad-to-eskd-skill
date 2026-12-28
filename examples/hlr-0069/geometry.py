"""One solid fixture flange with a fixed-position flat and irregular mounting pattern."""
import math,json,copy,sys
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path, mutation=None):
    r=copy.deepcopy(R)
    f,b,q,m=(r[k] for k in ('flange','boss','bore','mounts'))
    if mutation=='flat_shift':f['flat_x']+=.5
    if mutation=='boss_chamfer':b['top_chamfer']+=.2
    if mutation=='bore_depth':q['counterbore_depth']+=.5
    if mutation=='bore_chamfer':q['bottom_chamfer']+=.2
    if mutation=='third_mount_shift':m['centers'][2][0]+=.5
    if mutation=='counterbore_wrong_mount':m['counterbore_index']=2
    if mutation=='counterbore_reverse':m['reverse']=True
    rf=f['diameter']/2; t=f['thickness']; rb=b['diameter']/2; H=b['total_height']; k=b['top_chamfer']
    a=cq.Solid.makeCylinder(rf,t).fuse(cq.Solid.makeCylinder(rb,H-k-t,cq.Vector(0,0,t))).fuse(cq.Solid.makeCone(rb,rb-k,k,cq.Vector(0,0,H-k)))
    a=a.cut(cq.Solid.makeBox(rf-f['flat_x']+1,2*rf+2,t+2,cq.Vector(f['flat_x'],-rf-1,-1)))
    d=q['diameter']/2
    a=a.cut(cq.Solid.makeCylinder(d,H+2,cq.Vector(0,0,-1)))
    a=a.cut(cq.Solid.makeCylinder(q['counterbore']/2,q['counterbore_depth']+1,cq.Vector(0,0,H-q['counterbore_depth'])))
    a=a.cut(cq.Solid.makeCone(d+q['bottom_chamfer'],d,q['bottom_chamfer']))
    for i,(x,y) in enumerate(m['centers'],1):
        a=a.cut(cq.Solid.makeCylinder(m['diameter']/2,t+2,cq.Vector(x,y,-1)))
        if i==m['counterbore_index']:
            z=-1 if m.get('reverse') else t-m['counterbore_depth']
            a=a.cut(cq.Solid.makeCylinder(m['counterbore']/2,m['counterbore_depth']+1,cq.Vector(x,y,z)))
    a=a.clean(); assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path))
    return a
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0069.step')
