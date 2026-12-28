from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    w=96+(1 if mut=='length' else 0);s=cq.Solid.makeBox(w,72,46)
    ay=30+(1 if mut=='shift_top' else 0);bx=58+(1 if mut=='shift_bottom' else 0)
    if mut=='mirror_top':ay=42
    da=14+(1 if mut=='depth_top' else 0);db=15+(18 if mut=='touch' else 0)
    aa,ab=(60,90) if mut=='swap_angles' else (90,60)
    if mut=='wrong_angle':ab=65
    a=math.tan(math.radians(aa/2));b=math.tan(math.radians(ab/2))
    t=46-da
    p=cq.Wire.makePolygon([V(-1,ay-(da+1)*a,47),V(-1,ay,t),V(-1,ay+(da+1)*a,47),V(-1,ay-(da+1)*a,47)])
    s=s.cut(cq.Solid.extrudeLinear(p,[],V(w+2,0,0)))
    q=cq.Wire.makePolygon([V(bx-(db+1)*b,-1,-1),V(bx, -1,db),V(bx+(db+1)*b,-1,-1),V(bx-(db+1)*b,-1,-1)])
    s=s.cut(cq.Solid.extrudeLinear(q,[],V(0,74,0)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,0,58,1,(0,1,0)),cut_projection(s,1,30,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0274.step')
