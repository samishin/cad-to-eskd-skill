from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    l=96;w=40;h=18;lf=20;rt=72;step=2;relief=6;c1=1;c2=1
    if mut=='length':l+=1
    if mut=='height':h+=.5
    if mut=='left_support':lf+=.5
    if mut=='right_support':rt+=.5
    if mut=='step':step+=.5
    if mut=='relief':relief+=.5
    if mut=='left_chamfer':c1=1.5
    if mut=='right_chamfer':c2=1.5
    xz=[(0,0),(lf,0),(lf,relief),(rt,relief),(rt,step),(l,step),(l,h-c2),(l-c2,h),(c1,h),(0,h-c1)]
    s=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,0,z) for x,z in xz],close=True),[],V(0,w,0))
    slot=[list(q) for q in R['slot_xy_vertices_mm']]
    if mut=='slot_shift':
        for q in slot:q[1]+=1
    if mut=='slot_narrow':
        slot[4][1]+=1;slot[5][1]+=1
    if mut=='slot_wide':
        slot[2][1]+=1;slot[3][1]+=1
    if mut=='slot_transition':
        slot[3][0]+=1;slot[4][0]+=1
    hole=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,-1) for x,y in slot],close=True),[],V(0,0,20 if mut!='blind_slot' else 12))
    s=s.cut(hole).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,12,-1,(1,0,0)),cut_projection(s,0,56,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0217.step')
