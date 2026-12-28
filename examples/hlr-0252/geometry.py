from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    r=40+(1 if mut=='od' else 0);h=16+(1 if mut=='thickness' else 0)
    s=cq.Solid.makeCylinder(r,h,V())
    cut=30+(1 if mut=='flat_shift' else 0)
    s=s.cut(cq.Solid.makeBox(20,100,h+2,V(-50 if mut=='flat_mirror' else cut,-50,-1)))
    br=8+(.3 if mut=='bore' else 0);cb=13+(.3 if mut=='counterbore_dia' else 0);dep=3+(.3 if mut=='counterbore_depth' else 0)
    c=.5+(.2 if mut=='chamfer' else 0)
    s=s.cut(cq.Solid.makeCylinder(br,h+2,V(0,0,-1)))
    rev=mut=='reverse_counterbore'
    s=s.cut(cq.Solid.makeCylinder(cb,dep+1,V(0,0,h-dep if rev else -1)))
    if rev:s=s.cut(cq.Solid.makeCone(br+c,br,c,V(0,0,0)))
    else:s=s.cut(cq.Solid.makeCone(br,br+c,c,V(0,0,h-c)))
    if mut=='false_mask_hole':s=s.cut(cq.Solid.makeCylinder(3,.2,V(-21,2,0)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0252.step')
