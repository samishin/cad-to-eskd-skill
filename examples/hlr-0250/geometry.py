from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
D=math.sqrt(.5)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    s=cq.Solid.makeBox(80,50,8+(1 if mut=='base' else 0))
    def pad(x1,x2,y,w,z1,z2):
        wire=cq.Wire.makePolygon([V(x1,y,8),V(x2,y,8),V(x2,y,z2),V(x1,y,z1),V(x1,y,8)])
        return cq.Solid.extrudeLinear(wire,[],V(0,w,0))
    s=s.fuse(pad(10,30,6+(1 if mut=='shiftA' else 0),16,34 if mut=='reverseA' else 14,14 if mut=='reverseA' else 34+(1 if mut=='heightA' else 0)))
    s=s.fuse(pad(46,70,30,14+(1 if mut=='widthB' else 0),10 if mut=='reverseB' else 22,22 if mut=='reverseB' else 10))
    if mut=='mask_physical':s=s.cut(cq.Solid.makeBox(2,2,2,V(20,12,23)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,14,-1,(1,0,0)),cut_projection(s,1,37,-1,(1,0,0)),hlr(s,(-D,0,D),(D,0,D))
if __name__=='__main__':make_model(ROOT/'SPURV-0250.step')
