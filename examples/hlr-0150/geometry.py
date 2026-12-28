"""Civil educational plate: two genuine spherical caps removed, independent holes and local bottom rebate."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);p=k['plate'];a,b=k['sockets'];h1,h2=k['holes'];t=k['bottom_step']
    if mutation=='length':p['length']+=.3
    if mutation=='width':p['width']+=.3
    if mutation=='height':p['height']+=.3
    if mutation=='radius1':a['radius']+=.3
    if mutation=='radius2':b['radius']+=.3
    if mutation=='depth1':a['depth']+=.3
    if mutation=='depth2':b['depth']+=.3
    if mutation=='socket1_x':a['center'][0]+=.5
    if mutation=='socket2_y':b['center'][1]+=.5
    if mutation=='swap_sockets':a['radius'],b['radius']=b['radius'],a['radius'];a['depth'],b['depth']=b['depth'],a['depth']
    if mutation=='hole1_x':h1['center'][0]+=.5
    if mutation=='hole2_y':h2['center'][1]+=.5
    if mutation=='hole1_d':h1['diameter']+=.3
    if mutation=='hole2_d':h2['diameter']+=.3
    if mutation=='step_x':t['x_start']+=.3
    if mutation=='step_y':t['y_start']+=.3
    if mutation=='step_depth':t['depth']+=.3
    H=p['height'];s=cq.Solid.makeBox(p['length'],p['width'],H)
    for i,e in enumerate((a,b)):
        x,y=e['center'];rad=e['radius'];dep=e['depth']
        if mutation=='cone_instead' and i==0:tool=cq.Solid.makeCone(0,math.sqrt(2*rad*dep-dep*dep),dep,cq.Vector(x,y,H-dep),cq.Vector(0,0,1))
        else:tool=cq.Solid.makeSphere(rad,cq.Vector(x,y,H+rad-dep),angleDegrees1=-90,angleDegrees2=90)
        s=s.cut(tool)
    for e in [h1,h2]:
        x,y=e['center'];s=s.cut(cq.Solid.makeCylinder(e['diameter']/2,H+2,cq.Vector(x,y,-1),cq.Vector(0,0,1)))
    x,y=t['x_start'],t['y_start'];s=s.cut(cq.Solid.makeBox(30,35,t['depth']+1,cq.Vector(x,y,-1))).clean()
    if mutation=='shift':s=s.translate(cq.Vector(.2,0,0))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,25,-1,(1,0,0)),cut_projection(s,1,42,1,(-1,0,0)),cut_projection(s,1,62,-1,(1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0150.step')
