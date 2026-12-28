from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
P=[(14,40),(35,40),(22,54)]
def build(mut=None):
    s=box(0,0,0,90 if mut!='length' else 91,60,30 if mut!='right_height' else 31)
    s=s.fuse(box(0,0,30,52 if mut!='step' else 53,60,48 if mut!='height' else 49))
    yy=22 if mut!='ellipse_shift' else 23;zz=30;ry=9 if mut!='ellipse_width' else 10;rz=6 if mut!='ellipse_height' else 7
    depth=42 if mut!='ellipse_depth' else 43
    ed=cq.Edge.makeEllipse(ry,rz,V(-1,yy,zz),V(1,0,0),V(0,1,0))
    tube=cq.Solid.extrudeLinear(cq.Wire.assembleEdges([ed]),[],V(depth+1,0,0))
    if mut!='ellipse_missing':s=s.cut(tube)
    pp=P if mut!='equal_area_triangle' else [(14,40),(35,40),(27,54)]
    if mut=='triangle_shift':pp=[(x+1,y) for x,y in pp]
    z=13 if mut!='triangle_depth' else 12
    tri=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,z) for x,y in pp],close=True),[],V(0,0,50-z))
    if mut!='triangle_missing':s=s.cut(tri)
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    return s
def make_model(path,mut=None):s=build(mut);cq.exporters.export(s,str(path),exportType='STEP');return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,22,-1,(1,0,0)),cut_projection(s,0,25,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0254.step')
