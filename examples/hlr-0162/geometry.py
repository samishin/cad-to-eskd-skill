"""Civil educational prism: twin genuine open cylindrical grooves; separate oblique rectangular pocket."""
import json,sys,math,copy
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);a,b=k['grooves'];q=k['slot'];L,W,H=k['length'],k['width'],k['height']
    if mutation=='length':L+=.3
    if mutation=='width':W+=.3
    if mutation=='height':H+=.3
    for name,g in [('a',a),('b',b)]:
        for field in ('x','radius','depth'):
            if mutation==name+'_'+field:g[field]+=.3
    if mutation=='swap':a['radius'],a['depth'],b['radius'],b['depth']=b['radius'],b['depth'],a['radius'],a['depth']
    for field in ('length','width','depth','angle_deg'):
        if mutation=='slot_'+field:q[field]+=.5
    if mutation=='slot_x':q['center_xy'][0]+=.3
    if mutation=='slot_y':q['center_xy'][1]+=.3
    if mutation=='reverse_slot':q['angle_deg']=-q['angle_deg']
    s=cq.Solid.makeBox(L,W,H,cq.Vector(0,-W/2,0))
    for g in (a,b):
        r=g['radius'];z=H+r-g['depth']
        s=s.cut(cq.Solid.makeCylinder(r,W+2,cq.Vector(g['x'],-W/2-1,z),cq.Vector(0,1,0)))
    c=cq.Solid.makeBox(q['length'],q['width'],q['depth']+1,cq.Vector(-q['length']/2,-q['width']/2,-1)).rotate(cq.Vector(0,0,0),cq.Vector(0,0,1),q['angle_deg']).translate(cq.Vector(*q['center_xy'],0))
    s=s.cut(c).clean()
    if mutation=='shift':s=s.translate(cq.Vector(0,.3,0))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,20,1,(0,1,0)),cut_projection(s,0,72,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0162.step')
