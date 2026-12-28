"""Authored civil castellated/slotted adjustment nut, nominal BRep."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts'
if not SCRIPTS.exists():SCRIPTS=ROOT.parents[2]/'cad-skill-user-work'/'scripts'
assert SCRIPTS.exists(),SCRIPTS
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,t,a=r['body'],r['thread'],r['slots'];angle0=0
    if mutation=='outer_diameter':b['outer_diameter']+=.5
    if mutation=='height':b['height']+=.5
    if mutation=='outside_bevel':b['lower_outer_chamfer']+=.3
    if mutation=='bore':t['pilot']+=.5
    if mutation=='entry_bevel':t['entry_chamfers']-=.3
    if mutation=='slot_width':a['width']+=.3
    if mutation=='slot_depth':a['depth']+=.3
    if mutation=='slot_root':a['opposing_root_planes_distance']+=.4
    if mutation=='slot_count':a['count']-=1
    if mutation=='slot_phase':angle0=8
    h=b['height'];ro=b['outer_diameter']/2;ch=b['lower_outer_chamfer'];ri=t['pilot']/2;k=t['entry_chamfers']
    nut=cq.Solid.makeCone(ro-ch,ro,ch).fuse(cq.Solid.makeCylinder(ro,h-ch,cq.Vector(0,0,ch)))
    nut=nut.cut(cq.Solid.makeCylinder(ri,h+2,cq.Vector(0,0,-1)))
    nut=nut.cut(cq.Solid.makeCone(ri+k,ri,k,cq.Vector(0,0,0)))
    nut=nut.cut(cq.Solid.makeCone(ri,ri+k,k,cq.Vector(0,0,h-k)))
    root=a['opposing_root_planes_distance']/2;w=a['width'];d=a['depth']
    for i in range(a['count']):
        cut=cq.Solid.makeBox(ro-root+2,w,d+1,cq.Vector(root,-w/2,h-d))
        cut=cut.rotate((0,0,0),(0,0,1),angle0+i*a['angular_step_deg'])
        nut=nut.cut(cut)
    nut=nut.clean();assert nut.isValid() and len(nut.Solids())==1
    cq.exporters.export(nut,str(path));return nut
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0083.step')
