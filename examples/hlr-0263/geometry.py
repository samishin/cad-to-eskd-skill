from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    s=cq.Solid.makeCylinder(40+(1 if mut=='od' else 0),8).cut(cq.Solid.makeCylinder(12+(.2 if mut=='bore' else 0),8))
    # Lofted triangular radial wedge, clipped to exact ring. Roof flank is ruled,
    # passes radial lines at constant z, not a normative gear tooth.
    k=math.tan(math.pi/8);h=5+(1 if mut=='height' else 0)
    def wire(x):
        return cq.Wire.makePolygon([V(x,-x*k,8),V(x,x*k,8),V(x,0,8+h),V(x,-x*k,8)])
    tooth=cq.Solid.makeLoft([wire(10),wire(45)],ruled=True)
    band=cq.Solid.makeCylinder(36+(1 if mut=='band' else 0),8,V(0,0,7.99)).cut(cq.Solid.makeCylinder(22+(1 if mut=='bandinner' else 0),8,V(0,0,7.99)))
    tooth=tooth.intersect(band).clean()
    ts=[tooth.rotate(V(),V(0,0,1),i*45+(1 if mut=='pitch' and i==1 else 0)) for i in range(7 if mut=='missing' else 8)]
    s=s.fuse(*ts).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):
    v=s.rotate(V(),V(0,0,1),-22.5)
    return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(v,1,0,-1,(1,0,0)),cut_projection(s,0,30,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0263.step')
