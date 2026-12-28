from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    l,w,h,c=96,52,36,1
    if mut=='length':l+=.5
    if mut=='chamfer':c+=.5
    outline=[(0,0),(l,0),(l,h),(c,h),(0,h-c)]
    s=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,0,z) for x,z in outline],close=True),[],V(0,w,0))
    def box(x,y,z,dx,dy):
        return cq.Solid.makeBox(dx,dy,h-z+1,V(x,y,z))
    s=s.cut(box(18,12,24 if mut!='floor1' else 24.5,60,28))
    s=s.cut(box(28 if mut!='pocket_x' else 28.5,18,12 if mut!='floor2' else 12.5,40,16))
    for x,dx,r in ((0,1,5),(l,-1,4)):
        rr=r+.5 if mut=='port_dia' and dx==1 else r
        s=s.cut(cq.Solid.makeCylinder(rr,35,V(x,26 if mut!='port_y' or dx==-1 else 26.5,18),V(dx,0,0)))
    for xx in (10,86):
        x=xx+.5 if mut=='hole_x' and xx==86 else xx
        s=s.cut(cq.Solid.makeCylinder(3,h,V(x,8,0),V(0,0,1)))
        s=s.cut(cq.Solid.makeCylinder(5,5 if mut!='counter_depth' else 5.5,V(x,8,h),V(0,0,-1)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,26,-1,(1,0,0)),cut_projection(s,1,8,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0226.step')
