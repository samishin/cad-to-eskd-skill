from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def arch(r,rf,t,y0,y1,xc=0):
    c=r+rf;ri=rf-t;s=math.sqrt(.5)
    def p(x,z):return V(xc+x,y0,z)
    def l(a,b):return cq.Edge.makeLine(p(*a),p(*b))
    def a(x,m,y):return cq.Edge.makeThreePointArc(p(*x),p(*m),p(*y))
    es=[a((-c,0),(-c+rf*s,rf-rf*s),(-r,rf)),
        a((-r,rf),(0,rf+r),(r,rf)),
        a((r,rf),(c-rf*s,rf-rf*s),(c,0)),
        l((c,0),(c,t)),
        a((c,t),(c-ri*s,rf-ri*s),(r+t,rf)),
        a((r+t,rf),(0,rf+r+t),(-r-t,rf)),
        a((-r-t,rf),(-c+ri*s,rf-ri*s),(-c,t)),
        l((-c,t),(-c,0))]
    w=cq.Wire.assembleEdges(es);assert w.IsClosed()
    return cq.Solid.extrudeLinear(w,[],V(0,y1-y0,0))
def make_model(path,m=None):
    lx=111 if m=='length' else 110;ly=81 if m=='width' else 80;t=2.2 if m=='thickness' else 2
    r=14.5 if m=='arch_radius' else 14;rf=5.5 if m=='foot_radius' else 5
    xc=.5 if m=='arch_x' else 0;c=r+rf
    y0=-7.5 if m=='bridge_width' else (-7 if m=='bridge_shift' else -8)
    y1=9 if m=='bridge_shift' else 8
    wl=-24.5 if m=='window_low' else -25;wh=25.5 if m=='window_high' else 25
    base=box(-lx/2,-ly/2,0,lx/2,ly/2,t)
    base=base.cut(box(xc-c,wl,-1,xc+c,wh,t+1))
    b=arch(r,rf,t,y0,y1,xc)
    if m=='bridge_gap':b=b.cut(box(xc-c-.1,y0-.1,-1,xc-c+.2,y1+.1,t+1))
    if m=='bridge_missing':s=base
    else:s=base.fuse(b)
    if m=='window_filled':s=s.fuse(box(xc-c,wl,0,xc+c,y0,t))
    if m!='hole1_missing':s=s.cut(cq.Solid.makeCylinder(2.75 if m=='hole1_d' else 2.5,t+2,V(-43.5 if m=='hole1_x' else -43,-30.5 if m=='hole1_y' else -31,-1)))
    if m!='hole2_missing':s=s.cut(cq.Solid.makeCylinder(3.75 if m=='hole2_d' else 3.5,t+2,V(43.5 if m=='hole2_x' else 44,30.5 if m=='hole2_y' else 31,-1)))
    if m=='extra_hole':s=s.cut(cq.Solid.makeCylinder(2,t+2,V(35,0,-1)))
    s=s.clean();assert s.isValid()
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0275.step')
