from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def slope(deg):return math.tan(math.radians(deg))
def floor(x,z,deg):return z+(x-40)*slope(deg)
def wedge(z,deg,top):
    # Polygon in XZ plane extruded along +Y across the source block, exact planar boundary.
    x0,x1=-2,82;y=-2
    pts=[V(x0,y,floor(x0,z,deg)),V(x1,y,floor(x1,z,deg)),V(x1,y,65 if top else -5),V(x0,y,65 if top else -5)]
    w=cq.Wire.makePolygon(pts+[pts[0]]);return cq.Solid.extrudeLinear(w,[],V(0,68,0))
def model(path,mut=None):
    s=cq.Solid.makeBox(80 if mut!='width' else 81,64,60)
    c1=(40 if mut!='offset_upper' else 41,32);c2=(40,32 if mut!='offset_lower' else 33)
    topz,botz=(37,22) if mut!='swap_depth' else (38,23)
    alpha,beta=(12,6)
    if mut=='invert_slope':alpha,beta=-12,-6
    if mut=='top_angle':alpha=11
    if mut=='bottom_angle':beta=7
    if mut=='parallel_web':beta=12
    if mut=='top_depth':topz-=1
    if mut=='bottom_depth':botz+=1
    t1=cq.Solid.makeCylinder(20 if mut!='top_inner' else 21,65,V(*c1,-2),V(0,0,1)).intersect(wedge(topz,alpha,True))
    t2=cq.Solid.makeCylinder(17 if mut!='bottom_inner' else 18,65,V(*c2,-2),V(0,0,1)).intersect(wedge(botz,beta,False))
    s=s.cut(t1,t2)
    s=s.cut(cq.Solid.makeCylinder(25 if mut!='top_entry' else 26,8 if mut!='top_step' else 9,V(*c1,54 if mut!='top_step' else 53),V(0,0,1)))
    s=s.cut(cq.Solid.makeCylinder(22 if mut!='bottom_entry' else 23,7 if mut!='bottom_step' else 8,V(*c2,-2),V(0,0,1)))
    if mut=='through_web':s=s.cut(cq.Solid.makeCylinder(2,30,V(40,32,15),V(0,0,1)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
    xs=cq.importers.importStep(str(path)).vals();assert len(xs)==1 and xs[0].isValid() and len(xs[0].Solids())==1
    return xs[0].Solids()[0]
def views(s):
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,32,-1,(1,0,0)),cut_projection(s,0,40,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0273.step')
