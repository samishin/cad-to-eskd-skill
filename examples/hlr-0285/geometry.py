from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def wedge(z0,k):
    xy=[(-55,-55),(55,-55),(55,55),(-55,55)]
    a=[V(x,y,-5) for x,y in xy];b=[V(x,y,z0+k*y) for x,y in xy]
    rows=[a[::-1],b]+[[a[i],a[(i+1)%4],b[(i+1)%4],b[i]] for i in range(4)]
    return cq.Solid.makeSolid(cq.Shell.makeShell([cq.Face.makeFromWires(cq.Wire.makePolygon(q+[q[0]])) for q in rows])).clean()
def ring(ri,ro,h,z):return cq.Solid.makeCylinder(ro,h,V(0,0,z)).cut(cq.Solid.makeCylinder(ri,h,V(0,0,z)))
def build(mut=None):
    s=ring(10,48,8,0).fuse(ring(33 if mut!='groove_outer' else 32,48,4,8),ring(10,28 if mut!='groove_inner' else 29,6,8))
    groups=[(34,45,12,18.5,.18,8,24,0),(17,27,14,17.5,-.28,6,30,0)]
    for j,(ri,ro,land,z,k,n,w,phase) in enumerate(groups):
        if j==0:
            if mut=='outer_radius':ro=46
            if mut=='outer_slope':k=-.18
            if mut=='outer_height':z=19
            if mut=='outer_count':n=7
            if mut=='outer_span':w=26
        else:
            if mut=='inner_radius':ri=18
            if mut=='inner_slope':k=-.25
            if mut=='inner_height':z=18
            if mut=='inner_count':n=5
            if mut=='inner_span':w=28
            if mut=='inner_phase':phase=5
        for i in range(n):
            if mut=='missing_outer' and j==0 and i==1:continue
            wi=w+(2 if mut=='single_width_swap' and j==0 and i==1 else -2 if mut=='single_width_swap' and j==0 and i==2 else 0)
            prism=cq.Workplane('XZ').polyline([(ri,land-.5),(ro,land-.5),(ro,40),(ri,40)]).close().revolve(wi,(0,0),(0,1)).val().rotate((0,0,0),(0,0,1),-wi/2)
            tooth=prism.intersect(wedge(z,k)).rotate((0,0,0),(0,0,1),i*360/n+phase+(3 if mut=='one_shift' and j==0 and i==2 else 0))
            s=s.fuse(tooth)
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid() and len(s.Solids())==1,'one solid';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,40,1,(0,1,0)),cut_projection(s,0,22,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0285.step')
