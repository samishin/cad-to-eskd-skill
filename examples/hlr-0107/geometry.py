"""Civil educational wedge fixture for a measuring bench."""
from pathlib import Path
import copy,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
N=(-5/13,0,12/13);UAX=(12/13,0,5/13)
def point(u,v):return cq.Vector(12*u/13,v,20+5*u/13)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o=r['base'];w=r['window'];l=r['understep'];h=r['holes']
    if mutation=='height':o['right_height']=60.3
    if mutation=='width':o['width']=60.2
    if mutation=='length':o['length']=96.2
    if mutation=='hole1_u':h[0]['u']+=.5
    if mutation=='hole1_v':h[0]['v']+=.5
    if mutation=='hole1_d':h[0]['diameter']+=.2
    if mutation=='hole1_depth':h[0]['depth']+=.4
    if mutation=='hole2_u':h[1]['u']+=.5
    if mutation=='hole2_v':h[1]['v']+=.5
    if mutation=='hole2_d':h[1]['diameter']+=.2
    if mutation=='swap_holes':h[0]['u'],h[1]['u']=h[1]['u'],h[0]['u'];h[0]['v'],h[1]['v']=h[1]['v'],h[0]['v']
    if mutation=='window_x':w['x_min']+=.5;w['x_max']+=.5
    if mutation=='window_y':w['y_min']+=.5;w['y_max']+=.5
    if mutation=='window_width':w['y_max']+=.4
    if mutation=='step_x':l['x_min']+=.5
    if mutation=='step_y':l['y_max']+=.5
    if mutation=='step_depth':l['depth']+=.3
    pts=[(0,0),(o['length'],0),(o['length'],o['right_height']),(0,o['left_height']),(0,0)]
    wire=cq.Wire.makePolygon([cq.Vector(x,0,z) for x,z in pts]);s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,o['width'],0))
    s=s.cut(cq.Solid.makeBox(w['x_max']-w['x_min'],w['y_max']-w['y_min'],o['right_height']+3,cq.Vector(w['x_min'],w['y_min'],-1)))
    s=s.cut(cq.Solid.makeBox(o['length']-l['x_min']+1,l['y_max'],l['depth']+1,cq.Vector(l['x_min'],0,-1)))
    for i,q in enumerate(h):
        p=point(q['u'],q['v']);n=cq.Vector(*N)
        if i==1 and mutation=='hole2_vertical':n=cq.Vector(0,0,1)
        if i==0:height=q['depth']+3
        else:height=100
        s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,height,p+n*3,-n))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,N,UAX),cut_projection(s,1,14,-1,(1,0,0)),cut_projection(s,1,42,1,(-1,0,0)),cut_projection(s,0,82,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0107.step')
