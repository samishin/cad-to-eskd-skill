"""Civil educational stepped sleeve with an actual internal torus and offset radially-open end slot."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);o=k['outside'];b=k['bore'];g=k['inner_groove'];q=k['end_slot'];L=k['length']
    if mutation=='length':L+=.3
    for name,obj,fields in [('outer',o,('d1','d2','step_x','chamfer')),('bore',b,('d1','d2','step_x')),('groove',g,('center_x','radius')),('slot',q,('depth','z_lower','width'))]:
        for f in fields:
            if mutation==name+'_'+f:obj[f]+=.3
    if mutation=='reverse_slot':q['z_lower']=-q['z_lower']-q['width']
    axis=cq.Vector(1,0,0);r1=o['d1']/2;r2=o['d2']/2;ch=o['chamfer'];st=o['step_x']
    prof=[(0,0),(0,r1-ch),(ch,r1),(st,r1),(st,r2),(L,r2),(L,0)]
    s=cq.Workplane('XY').polyline(prof).close().revolve(360,(0,0),(1,0)).val()
    s=s.cut(cq.Solid.makeCylinder(b['d1']/2,L+2,cq.Vector(-1,0,0),axis))
    s=s.cut(cq.Solid.makeCylinder(b['d2']/2,L-b['step_x']+1,cq.Vector(b['step_x'],0,0),axis))
    t=cq.Solid.makeTorus(b['d1']/2,g['radius'],cq.Vector(g['center_x'],0,0),axis)
    s=s.cut(t)
    sl=cq.Solid.makeBox(q['depth']+1,36,q['width'],cq.Vector(L-q['depth'],0,q['z_lower']))
    if mutation=='opposite_slot_side':sl=sl.mirror('XZ')
    s=s.cut(sl).clean()
    if mutation=='shift':s=s.translate(cq.Vector(0,0,.2))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,51,1,(0,1,0)),cut_projection(s,2,7,1,(1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0166.step')
