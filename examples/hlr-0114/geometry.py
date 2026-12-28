"""Civil fixture nut: opposite flats, unequal slots on opposite faces/sides, pilot bore only."""
from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,t,a,c=r['body'],r['thread'],*r['slots']
    if mutation=='diameter':b['diameter']+=.5
    if mutation=='length':b['length']+=.5;c['face_x']=b['length']
    if mutation=='flats':b['across_flats']+=.4
    if mutation=='offset_flats':b['flats_planes_z_mm']=[-21.7,22.3]
    if mutation=='bore':t['pilot_diameter']+=.4
    if mutation=='chamfer':t['entry_chamfer']+=.25
    if mutation=='left_width':a['width']+=.5
    if mutation=='right_width':c['width']+=.5
    if mutation=='left_depth':a['axial_depth']+=.5
    if mutation=='right_depth':c['axial_depth']+=.5
    if mutation=='swap_slots':
        a['width'],c['width']=c['width'],a['width'];a['axial_depth'],c['axial_depth']=c['axial_depth'],a['axial_depth']
    if mutation=='wrong_slot_side':c['side_y']='+Y'
    if mutation=='slot_offset':a['center_z']=.5
    e=cq.Vector(1,0,0);V=lambda x:cq.Vector(x,0,0)
    L=b['length'];ro=b['diameter']/2;rp=t['pilot_diameter']/2;k=t['entry_chamfer']
    body=cq.Solid.makeCylinder(ro,L,V(0),e)
    zz=b['flats_planes_z_mm'] if mutation=='offset_flats' else [-b['across_flats']/2,b['across_flats']/2]
    body=body.intersect(cq.Solid.makeBox(L+2,2*ro+4,zz[1]-zz[0],cq.Vector(-1,-ro-2,zz[0])))
    cy=.4 if mutation=='bore_offset' else 0
    P=lambda x:cq.Vector(x,cy,0)
    hole=cq.Solid.makeCylinder(rp,L+2,P(-1),e)
    if mutation!='one_chamfer':hole=hole.fuse(cq.Solid.makeCone(rp,rp+k,k,P(L-k),e))
    hole=hole.fuse(cq.Solid.makeCone(rp+k,rp,k,P(0),e));body=body.cut(hole)
    for i,q in enumerate((a,c)):
        if mutation=='one_slot' and i==1:continue
        d=q['axial_depth'];x=-1 if i==0 else L-d;z=q['center_z']-q['width']/2
        y=0 if q['side_y']=='+Y' else -ro-2
        body=body.cut(cq.Solid.makeBox(d+1,ro+2,q['width'],cq.Vector(x,y,z)))
    body=body.clean();assert body.isValid() and len(body.Solids())==1
    cq.exporters.export(body,str(path));return body

def views(s):
    # First-angle front along +Z, right view from +X, left from -X.
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0114.step')
