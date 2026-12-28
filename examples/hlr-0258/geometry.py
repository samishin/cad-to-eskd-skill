from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def make_model(path,m=None):
    R0=16.5 if m=='head_d' else 16;h=16.5 if m=='head_h' else 16
    L=-12 if m=='flat_swap' else (-13.5 if m=='flat_left' else -14)
    U=14 if m=='flat_swap' else (12.5 if m=='flat_right' else 12)
    s=cq.Solid.makeCylinder(R0,h)
    s=s.cut(box(-20,-20,-1,L,20,h+1)).cut(box(U,-20,-1,20,20,h+1))
    s=s.fuse(cq.Solid.makeCylinder(9.5 if m=='shank_d' else 9,46-h,V(0,0,h)))
    relief_end=48.5 if m=='relief_end' else 48
    s=s.fuse(cq.Solid.makeCylinder(7.5 if m=='relief_d' else 7,relief_end-46,V(0,0,46)))
    top=80.5 if m=='length' else 80;rm=8.5 if m=='major_d' else 8;ch=.5 if m=='chamfer' else 1
    s=s.fuse(cq.Solid.makeCylinder(rm,top-ch-relief_end,V(0,0,relief_end)))
    if m=='no_chamfer':s=s.fuse(cq.Solid.makeCylinder(rm,ch,V(0,0,top-ch)))
    else:s=s.fuse(cq.Solid.makeCone(rm,rm-ch,ch,V(0,0,top-ch)))
    if m!='socket_missing':
        z=10.5 if m=='socket_depth' else 10
        x=.5 if m=='socket_offset' else 0
        s=s.cut(cq.Solid.makeCylinder(6.5 if m=='socket_d' else 6,z+1,V(x,0,-1)))
    if m!='cross_missing':
        y=.5 if m=='cross_y' else 0;z=7.5 if m=='cross_z' else 7
        r=2.75 if m=='cross_d' else 2.5
        if m=='cross_axis_wrong':s=s.cut(cq.Solid.makeCylinder(r,40,V(0,-20,z),V(0,1,0)))
        else:s=s.cut(cq.Solid.makeCylinder(r,15 if m=='cross_blind' else 40,V(-20,y,z),V(1,0,0)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0258.step')
