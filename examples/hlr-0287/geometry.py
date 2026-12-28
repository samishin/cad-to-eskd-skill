from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    rad=42+(mut=='outer');h=24+(mut=='body');r0=14+(mut=='bore_small');r1=26+(mut=='bore_large');z0=8+(mut=='cone_start');z1=20+(mut=='cone_end')
    s=cq.Solid.makeCylinder(rad,h)
    void=cq.Solid.makeCylinder(r0,z0+1,V(0,0,-1)).fuse(cq.Solid.makeCone(r0,r1,z1-z0,V(0,0,z0))).fuse(cq.Solid.makeCylinder(r1,h-z1+1,V(0,0,z1)))
    s=s.cut(void)
    specs=[(-30,60,5),(145,70,9)]
    if mut=='swap_heights':specs=[(-30,60,9),(145,70,5)]
    if mut=='rotate_right':specs[0]=(-29,60,5)
    if mut=='rotate_left':specs[1]=(144,70,9)
    if mut=='angle_right':specs[0]=(-31,62,5)
    if mut=='angle_left':specs[1]=(144,72,9)
    for a,d,z in specs:
        q=cq.Solid.makeCylinder(rad,z,V(0,0,h),V(0,0,1),d).cut(cq.Solid.makeCylinder(30+(mut=='seat_radius'),z,V(0,0,h)))
        s=s.fuse(q.rotate(V(0,0,0),V(0,0,1),a))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0287.step')
