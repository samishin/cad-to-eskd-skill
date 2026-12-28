from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(xa,xb,ya,yb,za,zb):return cq.Solid.makeBox(xb-xa,yb-ya,zb-za,V(xa,ya,za))
def face(points):
    vv=[V(*q) for q in points];return cq.Face.makeFromWires(cq.Wire.makePolygon(vv+[vv[0]]))
def cutter(vv,top=21):
    lo=list(vv);hi=[(x,y,top) for x,y,z in lo]
    faces=[face(lo[::-1]),face(hi)]+[face([lo[i],lo[(i+1)%3],hi[(i+1)%3],hi[i]]) for i in range(3)]
    sh=cq.Shell.makeShell(faces);s=cq.Solid.makeSolid(sh)
    assert s.isValid() and len(s.Solids())==1 and s.Volume()>0,'true planar wedge void'
    return s
def build(mut=None):
    v0=(-30,0,9 if mut!='floor0_height' else 10);v1=(18,-24,8 if mut!='floor1_height' else 7);v2=(18,24,12 if mut!='floor2_height' else 11)
    c=(0,0,4 if mut!='node_height' else 5)
    if mut=='mirror_slope':v1,v2=(18,-24,12),(18,24,8)
    if mut=='center_shift':c=(2,0,4)
    if mut=='opening_shift':v0=(-29,0,9)
    if mut=='removed_slope':v0,v1,c=(-30,0,4),(18,-24,4),(0,0,4)
    fs=[(v0,v1,c),(v1,v2,c),(v2,v0,c)]
    if mut=='missing_facet':fs=fs[:2]
    void=cutter(fs[0])
    for ff in fs[1:]:void=void.fuse(cutter(ff))
    void=void.clean()
    if mut!='bridge_missing':
        xa=-13 if mut!='bridge_shift' else -12;xb=xa+(6 if mut!='bridge_width' else 8);za=16 if mut!='bridge_thickness' else 15
        if mut=='bridge_wrong_seam':xa,xb=8,14
        if mut=='bridge_not_overhang':za,xb=4,-7
        bridge=box(xa,xb,-34,34,za,21)
        if mut=='bridge_hidden':bridge=box(xa,xb,-34,34,za,18)
        void=void.cut(bridge)
    s=box(-42,30,-34,34,0,20 if mut!='thickness' else 21).cut(void).clean()
    if mut=='blocked_underpass':s=s.fuse(box(-13,-7,-3,3,7,16)).clean()
    if mut=='bridge_left_anchor_cut':s=s.cut(box(-13,-7,-34,-10,16,21)).clean()
    if mut=='through_floor':s=s.cut(box(-1,1,-1,1,-1,6)).clean()
    return s
def make_model(path,mut=None):
    s=build(mut);assert s.isValid() and len(s.Solids())==1,'one actual valid body';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,-8,-1,(1,0,0)),cut_projection(s,1,12,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0313.step')
