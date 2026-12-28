from pathlib import Path
import math,json,hashlib,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ear(sign,x0,x1,z0,z1,t,r,ym=0):
    # positive local radial direction; mirrored X for left. True tangent quarter-circle.
    def v(x,z):return V(sign*x,ym-t/2,z)
    a,b,c,d,e=v(x0,z0),v(x1,z0),v(x1,z1-r),v(x1-r,z1),v(x0,z1)
    mid=v(x1-r+r/math.sqrt(2),z1-r+r/math.sqrt(2))
    w=cq.Wire.assembleEdges([cq.Edge.makeLine(a,b),cq.Edge.makeLine(b,c),cq.Edge.makeThreePointArc(c,mid,d),cq.Edge.makeLine(d,e),cq.Edge.makeLine(e,a)])
    return cq.Solid.extrudeLinear(w,[],V(0,t,0))
def make_model(path,mut=None):
    hd,hh=24,18
    if mut=='hub_diameter':hd+=.5
    if mut=='hub_height':hh+=.5
    l=[9,28,4,21,10,5];r=[9,34,4,25,14,7]
    keys={'left_reach':(l,1),'right_reach':(r,1),'left_height':(l,3),'right_height':(r,3),'left_width':(l,4),'right_width':(r,4),'left_radius':(l,5),'right_radius':(r,5),'left_inner':(l,0),'right_inner':(r,0),'left_z_lower':(l,2)}
    if mut in keys:
        v,i=keys[mut];v[i]+=.5
    if mut=='swapped_ears':l,r=r,l
    s=cq.Solid.makeCylinder(hd/2,hh).fuse(ear(-1,*l,ym=.5 if mut=='left_y_shift' else 0)).fuse(ear(1,*r))
    if mut!='missing_notch':
        nx=-20 if mut=='notch_wrong_side' else 20
        nz=21 if mut=='notch_wrong_side' else r[3]
        if mut=='notch_center':nx+=.5
        nr=3.5 if mut=='notch_radius' else 3
        tool=cq.Solid.makeCylinder(nr,20 if mut!='notch_blind' else 8,V(nx,-10,nz),V(0,1,0))
        s=s.cut(tool)
    ri=(14.335 if mut=='bore' else 13.835)/2
    k=1.2 if mut=='chamfer' else 1.5
    s=s.cut(cq.Solid.makeCylinder(ri,hh+2,V(0,0,-1)))
    s=s.cut(cq.Solid.makeCone(ri+k,ri,k,V(0,0,0)))
    s=s.cut(cq.Solid.makeCone(ri,ri+k,k,V(0,0,hh-k)))
    if mut=='mirror':s=s.mirror('YZ')
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0236.step')
