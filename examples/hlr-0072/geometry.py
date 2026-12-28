"""One-sided asymmetric bearing cup: actual STEP, HLR and cuts."""
import math,json,copy,sys
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);L,W,H=r['base'];b=r['boss'];s=r['seat'];p=r['slots'];m=r['mounts']
    if mutation=='boss_shift':b['center'][0]+=.5
    if mutation=='counterbore_depth':s['counterbore_depth']-=.5
    if mutation=='slot_reversal':p[0]['depth'],p[1]['depth']=p[1]['depth'],p[0]['depth']
    if mutation=='slot_y_shift':p[0]['y']=[8.5,16.5]
    if mutation=='mount_shift':m[1]['center'][1]+=.5
    if mutation=='chamfer_missing':s['bottom_chamfer']=0
    x,y=b['center'];z=b['total_height']
    a=cq.Solid.makeBox(L,W,H).fuse(cq.Solid.makeCylinder(b['diameter']/2,z-H,cq.Vector(x,y,H)))
    a=a.cut(cq.Solid.makeCylinder(s['diameter']/2,z+2,cq.Vector(x,y,-1)))
    a=a.cut(cq.Solid.makeCylinder(s['counterbore']/2,s['counterbore_depth']+1,cq.Vector(x,y,z-s['counterbore_depth'])))
    if s['bottom_chamfer']:a=a.cut(cq.Solid.makeCone(s['diameter']/2+s['bottom_chamfer'],s['diameter']/2,s['bottom_chamfer'],cq.Vector(x,y,0)))
    for q in p:
        a=a.cut(cq.Solid.makeBox(q['x'][1]-q['x'][0],q['y'][1]-q['y'][0],q['depth']+1,cq.Vector(q['x'][0],q['y'][0],H-q['depth'])))
    for q in m:
        a=a.cut(cq.Solid.makeCylinder(q['diameter']/2,H+2,cq.Vector(*q['center'],-1)))
    a=a.clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path))
    return a
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0))]+[cut_projection(s,1,y,-1,(1,0,0)) for y in (32,12,52)]
if __name__=='__main__':make_model(ROOT/'SPURV-0072.step')
