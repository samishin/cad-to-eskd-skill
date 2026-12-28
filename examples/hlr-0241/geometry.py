from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    rad,h=45,36
    if mut=='outer_diameter':rad+=.5
    if mut=='length':h+=.5
    a,b,d=14,9,16
    if mut=='ellipse_major':a+=.5
    if mut=='ellipse_minor':b+=.5
    if mut=='transition_depth':d+=.5
    if mut=='equal_area_circle':a=b=math.sqrt(126)
    if mut=='ellipse_rotation':a,b=b,a
    def outer(z):return cq.Wire.makeCircle(rad,V(0,0,z),V(0,0,1))
    r=17 if mut!='round_diameter' else 17.5
    if mut=='round_through':
        lowhole=cq.Wire.makeCircle(r,V(0,0,0),V(0,0,1))
    else:
        # Construct exact elliptical annular face directly rather than boolean trimming
        # (which otherwise emits approximated BSpline rim and wrong integrated volume).
        lowhole=cq.Wire.assembleEdges([cq.Edge.makeEllipse(max(a,b),min(a,b),V(.5 if mut=='ellipse_shift' else 0,0,0),V(0,0,1),V(1,0,0) if a>=b else V(0,1,0))])
    low=cq.Solid.extrudeLinear(outer(0),[lowhole],V(0,0,d))
    uphole=cq.Wire.makeCircle(r,V(0,.5 if mut=='round_shift' else 0,d),V(0,0,1))
    up=cq.Solid.extrudeLinear(outer(d),[uphole],V(0,0,h-d))
    s=low.fuse(up)
    sx,sy,sz,sr=30,0,40,10
    if mut=='sphere_x':sx+=.5
    if mut=='sphere_y':sy+=.5
    if mut=='sphere_z':sz+=.5
    if mut=='sphere_radius':sr+=.5
    if mut=='sphere_mirror':sx=-sx
    if mut=='sphere_bottom':sz=-4
    if mut!='sphere_missing':s=s.cut(cq.Solid.makeSphere(sr,V(sx,sy,sz),angleDegrees1=-90,angleDegrees2=90))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,0,1),(0,1,0)),hlr(s,(0,0,-1),(0,-1,0)),cut_projection(s,1,0,-1,(0,0,1))
if __name__=='__main__':make_model(ROOT/'SPURV-0241.step')
