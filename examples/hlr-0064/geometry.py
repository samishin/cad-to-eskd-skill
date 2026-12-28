"""Civil fixture locating plate, with two independently specified equal-nominal bores."""
from pathlib import Path
import copy,json
import cadquery as cq
from projection import section,loops,sample,visible_edges
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    p=copy.deepcopy(R);L,W,H=p['stock'];seats=p['seats'];mounts=p['mounts']
    if mutation=='entries_swap':
        for q in seats:q['entry']='bottom' if q['entry']=='top' else 'top'
    if mutation=='depth_swap':seats[0]['depth'],seats[1]['depth']=seats[1]['depth'],seats[0]['depth']
    if mutation=='axis_shift':seats[1]['x']-=.4
    if mutation=='diameter_wrong':seats[0]['diameter']=20.2
    if mutation=='counterbore_wrong':seats[1]['counterbore_diameter']=31.8
    if mutation=='mount_shift':mounts[3]['x']-=.3
    if mutation=='chamfer_wrong':seats[0]['chamfer']=.8
    s=cq.Solid.makeBox(L,W,H)
    for q in seats:
        x,y=q['x'],q['y'];hole=q['diameter']/2;cb=q['counterbore_diameter']/2;d=q['depth'];k=q['chamfer']
        s=s.cut(cq.Solid.makeCylinder(hole,H+2,cq.Vector(x,y,-1)))
        s=s.cut(cq.Solid.makeCylinder(cb,d+1,cq.Vector(x,y,H-d if q['entry']=='top' else -1)))
        # opposite opening only; exact modeled conical chamfer
        if q['entry']=='top':
            s=s.cut(cq.Solid.makeCone(hole+k,hole,k,cq.Vector(x,y,0)))
        else:
            s=s.cut(cq.Solid.makeCone(hole,hole+k,k,cq.Vector(x,y,H-k)))
    for q in mounts:s=s.cut(cq.Solid.makeCylinder(p['requirements']['mount_diameter']/2,H+2,cq.Vector(q['x'],q['y'],-1)))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
if __name__=='__main__':make_model(ROOT/'SPURV-0064.step')
