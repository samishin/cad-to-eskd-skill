from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,h,z=0,x=0,y=0):return cq.Solid.makeCylinder(r,h,V(x,y,z),V(0,0,1))
def arc_wire(cx,cy,z,r1=12,r2=36,delta=0):
    c=(r2-r1)/math.sqrt(2);es=[]
    for xc,yc,r,a in ((c,0,r1,-45),(0,-c,r2,45),(-c,0,r1,135),(0,c,r2,225)):
        def p(th):
            a=math.radians(th);return V(cx+xc+(r+delta)*math.cos(a),cy+yc+(r+delta)*math.sin(a),z)
        es.append(cq.Edge.makeThreePointArc(p(a),p(a+45),p(a+90)))
    return cq.Wire.assembleEdges(es)
def ellipse_wire(cx,cy,z,a,b,angle):
    v=math.radians(angle)
    return cq.Wire.assembleEdges([cq.Edge.makeEllipse(a,b,V(cx,cy,z),V(0,0,1),V(math.cos(v),math.sin(v),0))])
def top_groove(cx,cy,z,depth,delta,r1,r2,replace=None):
    if replace=='top_circle':
        w=lambda d:cq.Wire.assembleEdges([cq.Edge.makeCircle(24+d,V(cx,cy,z),V(0,0,1))])
    elif replace=='top_ellipse':w=lambda d:ellipse_wire(cx,cy,z,29+d,19+d,0)
    else:w=lambda d:arc_wire(cx,cy,z,r1,r2,d)
    return cq.Solid.extrudeLinear(w(delta),[w(-delta)],V(0,0,depth))
def bottom_groove(cx,cy,z,depth,a,b,ai,bi,angle):
    w=ellipse_wire(cx,cy,z,a,b,angle);wi=ellipse_wire(cx,cy,z,ai,bi,angle)
    return cq.Solid.extrudeLinear(w,[wi],V(0,0,depth))
def build(mut=None):
    H=24 if mut!='thickness' else 25;R=46 if mut!='outer_dia' else 45
    s=cyl(R,H)
    if mut!='bore_missing':s=s.cut(cyl(8 if mut!='bore_radius' else 9,H+2,-1,.5 if mut=='bore_shift' else 0,0))
    tx=-3 if mut!='top_shift_x' else -2;ty=2 if mut!='top_shift_y' else 3;td=6 if mut not in ('top_depth','web_breach') else 7 if mut=='top_depth' else 18;delta=2 if mut!='top_width' else 2.5
    R1=12 if mut!='top_radius' else 13;R2=36 if mut!='top_large_radius' else 35
    bx=4 if mut!='bottom_shift_x' else 3;by=-2 if mut!='bottom_shift_y' else -3;bd=7 if mut!='bottom_depth' else 8
    bo=(35,25) if mut!='bottom_outer_axes' else (34,25);bi=(28,16) if mut!='bottom_inner_axes' else (28,17);phi=30 if mut!='bottom_rotate' else -30
    if mut=='bottom_equal_width':bi=(28,18)
    if mut!='top_missing':
        z=H-td if mut!='swap_faces' else 0
        s=s.cut(top_groove(tx,ty,z,td,delta,R1,R2,mut))
    if mut!='bottom_missing':
        z=0 if mut!='swap_faces' else H-bd
        s=s.cut(bottom_groove(bx,by,z,bd,*bo,*bi,phi))
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid(),'valid CAD';assert mut is not None or len(s.Solids())==1,'one body';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,2,-1,(1,0,0)),cut_projection(s,0,4,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0306.step')
