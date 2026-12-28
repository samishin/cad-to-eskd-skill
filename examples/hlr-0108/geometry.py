"""Civil fixture pin; rotational solid and blind flat-bottom pilot hole, not helical thread."""
from pathlib import Path
import copy,json,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);segs=r['axis_segments'];b=r['bore'];c=r['external_chamfers']
    if mutation=='seat1_dia':segs[1]['diameter']+=.3
    if mutation=='seat2_dia':segs[3]['diameter']+=.4
    if mutation=='groove1_dia':segs[2]['diameter']+=.5
    if mutation=='groove2_dia':segs[4]['diameter']+=.5
    if mutation=='groove1_width':segs[2]['x'][1]+=.5;segs[3]['x'][0]+=.5
    if mutation=='groove2_width':segs[4]['x'][1]+=.5;segs[5]['x'][0]+=.5
    if mutation=='swap_grooves':segs[2]['diameter'],segs[4]['diameter']=segs[4]['diameter'],segs[2]['diameter']
    if mutation=='bore_depth':b['depth']+=1
    if mutation=='bore_diameter':b['diameter']+=.3
    if mutation=='mouth':b['mouth_chamfer']+=.2
    if mutation=='head_chamfer':c['head']+=.2
    if mutation=='tail_chamfer':c['tail']+=.2
    if mutation=='through':b['depth']=85
    e=cq.Vector(1,0,0);V=lambda x:cq.Vector(x,0,0)
    solids=[]
    for j,s in enumerate(segs):
        a,bx=s['x'];rad=s['diameter']/2
        if j==0:
            k=c['head'];solids.append(cq.Solid.makeCone(rad-k,rad,k,V(a),e));a+=k
        if j==len(segs)-1:
            k=c['tail'];solids.append(cq.Solid.makeCone(rad,rad-k,k,V(bx-k),e));bx-=k
        solids.append(cq.Solid.makeCylinder(rad,bx-a,V(a),e))
    body=solids[0].fuse(*solids[1:]).clean()
    cy=.35 if mutation=='bore_offset' else 0
    P=lambda x:cq.Vector(x,cy,0)
    hole=cq.Solid.makeCylinder(b['diameter']/2,b['depth']+1,P(-1),e)
    k=b['mouth_chamfer']; mouth=cq.Solid.makeCone(b['diameter']/2+k,b['diameter']/2,k,P(0),e)
    body=body.cut(hole.fuse(mouth)).clean()
    assert body.isValid() and len(body.Solids())==1
    cq.exporters.export(body,str(path));return body

def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0108.step')
