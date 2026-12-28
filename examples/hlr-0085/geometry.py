"""Civilian machine-work fixture training model. Thread envelopes only."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts', ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
NAMES=['P1_BODY','P2_SCREW','P3_LOCKNUT','P4_FOOT']
V=cq.Vector;XD=V(1,0,0)
def cyl(r,a,b,y=30,z=25):return cq.Solid.makeCylinder(r,b-a,V(a,y,z),XD)
def hexsolid(af,a,b):
    r=af/math.sqrt(3);points=[(30+r*math.cos(math.radians(30+i*60)),25+r*math.sin(math.radians(30+i*60))) for i in range(6)]
    return cq.Workplane("YZ",origin=(a,0,0)).polyline(points).close().extrude(b-a).val()
def parts(m=None):
    body=cq.Solid.makeBox(10,60,50).fuse(cyl(17,10,35)).cut(cyl(8,3,36))
    for y in (8,52):body=body.cut(cyl(3.5,-1,11, y,25 if m!='hole_shift' else 26))
    screw=cyl(8,15,57).fuse(hexsolid(22,57,64)).fuse(cyl(5,64,71))
    lock=hexsolid(27,35,43).cut(cyl(8,34,44))
    foot=cyl(15,64,79).cut(cyl(5,63,71 if m!='depth' else 72))
    return [s.clean() for s in (body,screw,lock,foot)]
def make_model(path,m=None):
    a=cq.Assembly(name='SPURV_0085')
    for n,s in zip(NAMES,parts(m)):
        if m=='missing' and n=='P3_LOCKNUT':continue
        name='P4_WRONG' if m=='name' and n=='P4_FOOT' else n
        a.add(s,loc=cq.Location(V(1 if m=='foot_shift' and n=='P4_FOOT' else 0,0,0)),name=name)
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected tree'
        d[c.name]=c.toCompound()
    return a,d
def views(a,d):
    whole=a.toCompound();remain=[];sections={}
    for n,sh in d.items():
        ss=sh.Solids()[0]
        sections[n]=cut_projection(ss,1,30,-1,(1,0,0))
        half=ss.intersect(cq.Solid.makeBox(100,80,100,V(-10,30,-10))).clean()
        assert half.isValid() and len(half.Solids())==1
        remain.append(ss if n in ('P2_SCREW','P3_LOCKNUT') else half)
    c=cq.Compound.makeCompound(remain)
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(1,0,0),(0,1,0)),hlr(c,(0,-1,0),(1,0,0)),sections
if __name__=='__main__':make_model(ROOT/'SPURV-0085.step')
