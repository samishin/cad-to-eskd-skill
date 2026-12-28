from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(0,0,a),V(0,0,1))
def sphere_band(r,z,a,b,tor=False):
    if tor:
        # Valid axis revolution of circular meridian segment with center displaced off axis.
        off=2;rr=r-off
        def p(q):return V(off+math.sqrt(rr*rr-(q-z)**2),0,q)
        w=cq.Wire.assembleEdges([cq.Edge.makeLine(V(0,0,a),p(a)),cq.Edge.makeThreePointArc(p(a),p(z),p(b)),cq.Edge.makeLine(p(b),V(0,0,b)),cq.Edge.makeLine(V(0,0,b),V(0,0,a))])
        return cq.Solid.revolve(w,[],360,V(0,0,0),V(0,0,1))
    return cq.Solid.makeSphere(r,V(0,0,z),V(0,0,1),-90,90).intersect(cq.Solid.makeBox(100,100,b-a,V(-50,-50,a))).clean()
def build(mut=None):
    a=25 if mut!='band_start' else 24;b=55 if mut!='band_end' else 56;z=40 if mut!='sphere_center' else 41;r=25 if mut!='sphere_radius' else 24
    q=sphere_band(r,z,a,b,mut=='torus')
    h=18 if mut!='flat_offset' else 17
    if mut!='flat_missing':
        if mut=='flat_mirror':q=q.cut(cq.Solid.makeBox(100,50,100,V(-50,-50-h,0)))
        elif mut=='flat_rotated':q=q.cut(cq.Solid.makeBox(50,100,100,V(h,-50,0)))
        elif mut=='flat_partial':q=q.cut(cq.Solid.makeBox(100,50,24,V(-50,h,32)))
        else:q=q.cut(cq.Solid.makeBox(100,50,100,V(-50,h,0)))
    s=cyl(14 if mut!='left_diameter' else 13,0,a).fuse(q).fuse(cyl(12 if mut!='right_diameter' else 13,b,80 if mut!='total_length' else 81))
    if mut!='ring_missing':
        l=10 if mut!='ring_shift' else 11;u=l+(6 if mut!='ring_width' else 7)
        if mut=='ring_mirror':l,u=64,70
        s=s.fuse(cyl(17 if mut!='ring_radius' else 19,l,u))
        if mut=='ring_flat':s=s.cut(cq.Solid.makeBox(100,50,10,V(-50,16,8)))
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid() and len(s.Solids())==1,'one actual valid body';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):
    return hlr(s,(0,1,0),(0,0,1)),hlr(s,(0,0,1),(0,-1,0)),cut_projection(s,0,0,-1,(0,0,1)),cut_projection(s,2,40,1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0310.step')
