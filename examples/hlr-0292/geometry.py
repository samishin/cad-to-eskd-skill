from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,h,x,y=0,z=0):return cq.Solid.makeCylinder(r,h,V(x,y,z),V(1,0,0))
def ring(ri,ro,h,x,y=0,z=0):return cyl(ro,h,x,y,z).cut(cyl(ri,h,x,y,z))
def line(a,b):return cq.Edge.makeLine(V(*a,0),V(*b,0))
def build(mut=None):
    x=44 if mut!='ellipse_shift' else 45;a=16 if mut!='ellipse_width' else 15;b=6 if mut!='ellipse_depth' else 5
    R0=26 if mut!='end_radius' else 25;R1=30 if mut!='outer_radius' else 31
    pts=[(0,0),(0,R0),(12,R0),(12,R1),(x-a,R1)]
    e=[line(a,b) for a,b in zip(pts,pts[1:])]
    if mut=='circle_relief':b=a
    if mut=='straight_relief':
        e.extend((line((x-a,R1),(x,R1-b)),line((x,R1-b),(x+a,R1))))
    else:e.append(cq.Edge.makeEllipse(a,b,V(x,R1,0),V(0,0,1),V(1,0,0),180,360))
    pts=[(x+a,R1),(76,R1),(76,R0),(88,R0),(88,0),(0,0)]
    e.extend(line(a,b) for a,b in zip(pts,pts[1:]))
    w=cq.Wire.assembleEdges(e);s=cq.Solid.revolve(w,[],360,V(0,0,0),V(1,0,0)).clean()
    s=s.cut(cyl(10 if mut!='bore_radius' else 11,90,-1,y=.5 if mut=='bore_shift' else 0))
    lr=(15,20,14);rr=(16,22,18)
    if mut=='left_depth':lr=(15,20,15)
    if mut=='right_depth':rr=(16,22,17)
    if mut=='left_radial_shift':lr=(16,21,14)
    if mut=='right_radial_shift':rr=(15,21,18)
    if mut=='left_width':lr=(15,21,14)
    if mut=='right_width':rr=(16,21,18)
    if mut=='swap_grooves':lr,rr=rr,lr
    if mut!='left_missing':s=s.cut(ring(lr[0],lr[1],lr[2]+1,-1,.4 if mut=='left_eccentric' else 0))
    if mut!='right_missing':s=s.cut(ring(rr[0],rr[1],rr[2]+1,88-rr[2],.4 if mut=='right_eccentric' else 0))
    if mut=='bridge':s=s.cut(ring(17,18,57,13))
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid(),'valid CAD';assert mut is not None or len(s.Solids())==1,'one solid';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):return hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0292.step')
