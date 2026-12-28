from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mutation=None):
    s=cq.Solid.makeBox(116+(1 if mutation=='length' else 0),80,44)
    y=48+(1 if mutation=='chamber_shift' else 0);z=28+(.5 if mutation=='chamber_floor' else 0)
    if mutation=='square_chamber':ch=cq.Solid.makeBox(56,20,45-z,V(32,y-10,z))
    else:ch=cq.Solid.makeBox(36,20,45-z,V(42,y-10,z)).fuse(cq.Solid.makeCylinder(10,45-z,V(42,y,z)),cq.Solid.makeCylinder(10,45-z,V(78,y,z))).clean()
    s=s.cut(ch)
    for k in ('P1','P2'):
        q=R[k];a=V(*q['entry_xyz']);angle=q['inclination_deg'];l=q['depth_axial_from_face'];r=q['diameter']/2
        if mutation==k+'_connect':l=q['negative_depth_connects']
        if mutation==k+'_depth':l+=.5
        if mutation==k+'_angle':angle+=3
        if mutation==k+'_reverse':angle=-angle
        if mutation==k+'_diameter':r+=.5
        if mutation==k+'_shift':a=a+V(.5,0,0) if k=='P1' else a+V(0,.5,0)
        t=math.radians(angle);d=V(0,math.cos(t),math.sin(t)) if k=='P1' else V(-math.cos(t),0,math.sin(t))
        tool=cq.Solid.makeCylinder(r,l+10,a-d*10,d)
        s=s.cut(tool).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    d1=R['P1']['d'];d2=R['P2']['d']
    return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,0,45,1,(0,1,0)),cut_projection(s,1,50,-1,(1,0,0)),hlr(s,tuple(-v for v in d1),(1,0,0)),hlr(s,tuple(-v for v in d2),(0,1,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0242.step')
