from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    s=cq.Solid.makeCylinder(22+(1 if mut=='body' else 0),64)
    s=s.fuse(cq.Solid.makeCylinder(30,8),cq.Solid.makeCylinder(30,8,V(0,0,56)))
    s=s.cut(cq.Solid.makeCylinder(10+(.3 if mut=='bore' else 0),66,V(0,0,-1)))
    za,zb=(42,22) if mut=='swap_z' else (22,42)
    a=V(1,0,0);b=V(0,1,0) if mut!='azimuth' else V(-math.sin(math.radians(5)),math.cos(math.radians(5)),0)
    for k,n,z,end,ro,rc,dc,rb,dep in [('A',a,za,36,9,6,4,4,12),('B',b,zb,38,8,5,3,3,14)]:
        if mut=='same_od' and k=='B':ro=9
        if mut=='open_bore' and k=='A':dep=28
        if mut=='missing_step' and k=='B':rc=rb
        if mut=='depth_swap' and k=='A':dep=14
        if mut=='end_shift' and k=='B':end+=1
        p=V(0,0,z)
        s=s.fuse(cq.Solid.makeCylinder(ro,end-18,p+n*18,n))
        s=s.cut(cq.Solid.makeCylinder(rb,dep+1,p+n*(end-dep),n),cq.Solid.makeCylinder(rc,dc+1,p+n*(end-dc),n))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,1,0),(-1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0270.step')
