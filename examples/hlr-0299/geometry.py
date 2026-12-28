from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(r,h,x=0,y=0,z=0):return cq.Solid.makeCylinder(r,h,V(x,y,z),V(0,0,1))
def wire(R,ri,t,h,phi):
    ro=ri+t;rc=R+ro;zc=ro;phi=math.radians(phi)
    def p(r,z):return V(r*math.cos(phi),r*math.sin(phi),z)
    def arc(r,a):
        th=math.radians(a);return p(rc+r*math.cos(th),zc+r*math.sin(th))
    e=[cq.Edge.makeThreePointArc(arc(ro,-90),arc(ro,-135),arc(ro,-180)),cq.Edge.makeLine(p(R,zc),p(R,h)),cq.Edge.makeLine(p(R,h),p(R+t,h)),cq.Edge.makeLine(p(R+t,h),p(R+t,zc)),cq.Edge.makeThreePointArc(arc(ri,-180),arc(ri,-135),arc(ri,-90)),cq.Edge.makeLine(p(rc,t),p(rc,0))]
    return cq.Wire.assembleEdges(e)
def circle_collar(R,ri,t,h):return cq.Solid.revolve(wire(R,ri,t,h,0),[],360,V(0,0,0),V(0,0,1))
def stadium_collar(R,ri,t,h,L):
    right=cq.Solid.revolve(wire(R,ri,t,h,-90),[],180,V(0,0,0),V(0,0,1)).translate(V(L/2,0,0))
    left=cq.Solid.revolve(wire(R,ri,t,h,90),[],180,V(0,0,0),V(0,0,1)).translate(V(-L/2,0,0))
    side=[cq.Solid.extrudeLinear(wire(R,ri,t,h,phi),[],V(L,0,0)).translate(V(-L/2,0,0)) for phi in (90,-90)]
    return right.fuse(left,*side).clean()
def stadium_volume(r,h,L,z):
    return box(-L/2,-r,z,L/2,r,z+h).fuse(cyl(r,h,-L/2,0,z),cyl(r,h,L/2,0,z)).clean()
def build(mut=None):
    t=2 if mut!='thickness' else 2.3; cx=-32 if mut!='circle_x' else -31;cy=-17 if mut!='circle_y' else -16
    sx=28 if mut!='stadium_x' else 27;sy=14 if mut!='stadium_y' else 15;angle=90 if mut=='stadium_rotate' else 0
    R=8 if mut!='circle_radius' else 9;ri=3 if mut!='circle_bend' else 3.5;h=14 if mut!='circle_height' else 15
    S=6 if mut!='stadium_radius' else 7;sr=4 if mut!='stadium_bend' else 3.5;sh=16 if mut!='stadium_height' else 17;L=20 if mut!='stadium_straight' else 18
    base=box(-65,-40,0,65,40,t)
    if mut!='circle_missing':
        base=base.cut(cyl(R+ri+t,t,cx,cy,0))
        c=circle_collar(R,ri,t,h).translate(V(cx,cy,0));base=base.fuse(c)
        if mut=='circle_closed':base=base.fuse(cyl(R+t,t,cx,cy,h-t))
    if mut!='stadium_missing':
        cut=stadium_volume(S+sr+t,t,L,0).rotate((0,0,0),(0,0,1),angle).translate(V(sx,sy,0))
        base=base.cut(cut)
        c=stadium_collar(S,sr,t,sh,L).rotate((0,0,0),(0,0,1),angle).translate(V(sx,sy,0));base=base.fuse(c)
        if mut=='stadium_closed':base=base.fuse(stadium_volume(S+t,t,L,sh-t).rotate((0,0,0),(0,0,1),angle).translate(V(sx,sy,0)))
    if mut=='bridge':base=base.cut(box(-32,-13,-.1,28,2,t+.1))
    return base.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid(),'valid CAD';assert mut is not None or len(s.Solids())==1,'one body';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,-17,-1,(1,0,0)),cut_projection(s,1,14,-1,(1,0,0)),cut_projection(s,0,28,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0299.step')
