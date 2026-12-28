from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    rad=44+(mut=='outer');h=22+(mut=='body');r0=20+(mut=='bore');s=cq.Solid.makeCylinder(rad,h).cut(cq.Solid.makeCylinder(r0,h,V(0,0,0)))
    ri=24+(mut=='groove_shift');ro=28+(mut=='groove_shift');gd=4+(mut=='groove_depth');z=h-gd if mut=='groove_top' else 0
    s=s.cut(cq.Solid.makeCylinder(ro,gd,V(0,0,z)).cut(cq.Solid.makeCylinder(ri,gd,V(0,0,z))))
    a=[(-40,80,31,6),(150,60,35,9)]
    if mut=='swap_pads':a=[(-40,80,35,9),(150,60,31,6)]
    if mut=='rotate_right':a[0]=(-39,80,31,6)
    if mut=='rotate_left':a[1]=(149,60,35,9)
    if mut=='seat_width':a[0]=(-40,80,32,6)
    if mut=='seat_angle':a[1]=(149,62,35,9)
    for st,da,ri,dh in a:
        q=cq.Solid.makeCylinder(rad,dh,V(0,0,h),V(0,0,1),da).cut(cq.Solid.makeCylinder(ri,dh,V(0,0,h)))
        s=s.fuse(q.rotate(V(0,0,0),V(0,0,1),st))
    x=33+(mut=='notch_start');y=-3+(mut=='notch_shift');w=6+(mut=='notch_width');zz=h-(mut=='notch_deep')
    c=cq.Solid.makeBox(15,w,12,V(x,y,zz))
    if mut=='notch_left':c=c.rotate(V(0,0,0),V(0,0,1),180)
    if mut!='no_notch':s=s.cut(c)
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,38,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0291.step')
