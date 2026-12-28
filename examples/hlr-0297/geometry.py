from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def curl(yc,ri,t,angle,direction,length):
    zc=ri+t
    def point(r,a):
        th=math.radians(a);return V(0,yc+r*math.cos(th),zc+r*math.sin(th))
    a0=-90;a1=a0+direction*angle/2;a2=a0+direction*angle
    ro=ri+t
    ed=[cq.Edge.makeThreePointArc(point(ro,a0),point(ro,a1),point(ro,a2)),cq.Edge.makeLine(point(ro,a2),point(ri,a2)),cq.Edge.makeThreePointArc(point(ri,a2),point(ri,a1),point(ri,a0)),cq.Edge.makeLine(point(ri,a0),point(ro,a0))]
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(ed),[],V(length,0,0))
def build(mut=None):
    t=2 if mut!='thickness' else 2.3;length=100 if mut!='length' else 102
    r1=4 if mut!='left_radius' else 4.5;r2=6 if mut not in ('right_radius','same_radius') else 5 if mut=='right_radius' else 4
    a1=240 if mut!='left_angle' else 235;a2=230 if mut not in ('right_angle','same_angle','almost_closed') else 225 if mut=='right_angle' else 240 if mut=='same_angle' else 340
    s=box(0,-30,0,length,30,t);left=curl(-30,r1,t,a1,-1,length);right=curl(30,r2,t,a2,1,length)
    if mut!='notch_missing':
        x0=40 if mut!='notch_shift' else 41;x1=58 if mut!='notch_shift' else 59
        if mut=='notch_width':x1=60
        y0=24 if mut!='notch_depth' else 25
        cut=box(x0,-50,-1,x1,50,30)
        if mut=='wrong_side':
            s=s.cut(box(x0,-45,-1,x1,-y0,30));left=left.cut(cut)
        else:
            s=s.cut(box(x0,y0,-1,x1,45,30));right=right.cut(cut)
    if mut!='left_missing':s=s.fuse(left)
    if mut!='right_missing':s=s.fuse(right)
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid(),'valid CAD';assert mut is not None or len(s.Solids())==1,'one body';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,20,1,(0,1,0)),cut_projection(s,0,50,1,(0,1,0)),cut_projection(s,0,80,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0297.step')
