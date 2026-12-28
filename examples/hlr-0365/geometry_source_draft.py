"""SOURCE PLAN ONLY, not executed or imported. Two static civil states."""
from pathlib import Path
import json
import cadquery as cq
R=json.loads((Path(__file__).parent/'requirements.json').read_text())
V=cq.Vector
def box(lo,hi):return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo))
def capsule(x0,x1,y,r,z0,z1):
    s=box((x0,y-r,z0),(x1,y+r,z1))
    for x in (x0,x1):s=s.fuse(cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0)))
    return s.clean()
def parts():
    base=box((0,0,0),(140,70,8)).cut(capsule(30,105,25,5,-1,9)).cut(box((42,46,-1),(120,52,9)))
    for x,y in ((12,12),(128,12),(12,58),(128,58)):base=base.cut(cq.Solid.makeCylinder(3,10,V(x,y,-1)))
    foot=box((-8,-10,0),(30,30,5));upright=box((-8,25,5),(30,30,17));t1=capsule(0,18,0,4,-6,0);t2=box((12,22,-6),(22,26,0));br=foot.fuse(upright).fuse(t1).fuse(t2).clean()
    return base.clean(),br

def assembly(state):
    # Later actual export needs independent XCAF read-back (names, defs, transforms).
    # No fused export, no continuous motion, no implied connection or fasteners.
    base,br=parts();a=cq.Assembly(name=R['assembly_states'][state]['root'])
    a.add(base,name='P1_BASE');t=R['assembly_states'][state]['occurrences'][1]['translation_xyz'];a.add(br,loc=cq.Location(V(*t)),name='P2_BRACKET');return a
