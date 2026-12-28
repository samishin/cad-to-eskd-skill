from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,h,x,y=0,z=0):return cq.Solid.makeCylinder(r,h,V(x,y,z),V(1,0,0))
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def build(mut=None):
    r0=18 if mut!='left_diameter' else 17.5;r1=20 if mut!='mid_diameter' else 20.5;r2=24 if mut!='cone_root' else 23;r3=14 if mut!='cone_tip' else 15
    x1=28 if mut!='shoulder' else 29;x2=60 if mut!='cone_start' else 61;x3=82 if mut!='total_length' else 83
    s=cyl(r0,x1,0).fuse(cyl(r1,x2-x1,x1),cq.Solid.makeCone(r2,r3,x3-x2,V(x2,0,0),V(1,0,0)))
    width=3 if mut!='slot_width' else 3.5;xc=58 if mut!='slot_start' else 57;yoff=.5 if mut=='slot_shift' else 0
    if mut!='slot_missing':s=s.cut(box(xc,-width/2+yoff,-30,x3+1,width/2+yoff,30))
    if mut=='one_cone_missing':s=s.cut(box(60,-30,-30,83,0,30))
    hy=4 if mut!='hole_mirror_y' else -4;hz=-6 if mut!='hole_mirror_z' else 6
    if mut=='hole_coaxial':hy,hz=0,0
    if mut=='hole_swap_xy':hy,hz=-6,4
    h=18 if mut!='hole_depth' else 19;rad=3.5 if mut!='hole_radius' else 3.8
    if mut=='hole_through':h=83
    if mut!='hole_missing':s=s.cut(cyl(rad,h+1,-1,hy,hz))
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid() and len(s.Solids())==1,'one solid';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,2,0,1,(1,0,0)),cut_projection(s,2,-6,1,(1,0,0)),cut_projection(s,0,72,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0290.step')
