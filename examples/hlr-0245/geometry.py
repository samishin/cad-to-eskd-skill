from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def rib(sign,y0,y1,zr,xf=49):
    p=[V(sign*35,y0,8),V(sign*xf,y0,8),V(sign*35,y0,zr)]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(p,close=True),[],V(0,y1-y0,0))
def cut_triangle(pts,z0,z1):return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,z0) for x,y in pts],close=True),[],V(0,0,z1-z0))
def make_model(path,mut=None):
    s=box(-50,-40,0,50 if mut!='base_length' else 50.5,40,8 if mut!='base_thickness' else 8.5)
    s=s.fuse(box(-35,-28,8,35 if mut!='body_width' else 35.5,28,40 if mut!='body_height' else 40.5))
    right=(-21,-13,26);left=(10,22,20)
    if mut=='swapped_rib_shapes':right=(-21,-9,20);left=(10,18,26)
    if mut=='right_rib_shift':right=(-20.5,-12.5,26)
    if mut=='left_rib_height':left=(10,22,20.5)
    if mut!='right_rib_missing':s=s.fuse(rib(1,*right,xf=48 if mut=='right_rib_extent' else 49))
    s=s.fuse(rib(-1,*left))
    p1=(-27,-39,8,-5,-28,14);p2=(6,28,8,34,38,17)
    if mut=='pad1_shift':p1=(-26.5,-39,8,-4.5,-28,14)
    if mut=='pad2_height':p2=(6,28,8,34,38,17.5)
    if mut=='pad2_width':p2=(6,28,8,34.5,38,17)
    if mut!='pad1_missing':s=s.fuse(box(*p1))
    s=s.fuse(box(*p2))
    upper=[(-24,-16),(24,-16),(-4,20)];lower=[(-15,-10),(15,-10),(-2.5,12.5)]
    if mut=='upper_same_area':upper[2]=(4,20)
    if mut=='lower_same_area':lower[2]=(2.5,12.5)
    if mut=='lower_shift':lower=[(x+.5,y) for x,y in lower]
    if mut=='upper_shift':upper=[(x,y+.5) for x,y in upper]
    if mut=='upper_vertex':upper[2]=(-4,20.5)
    if mut=='lower_vertex':lower[2]=(-2.5,13)
    if mut=='mirror_chambers':upper=[(-x,y) for x,y in upper];lower=[(-x,y) for x,y in lower]
    s=s.cut(cut_triangle(upper,30 if mut!='upper_depth' else 29.5,42))
    if mut!='lower_missing':s=s.cut(cut_triangle(lower,16 if mut!='lower_depth' and mut!='through_floor' else (-1 if mut=='through_floor' else 15.5),31))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),hlr(s,(1,0,0),(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0245.step')
