"""One educational civilian eye-ended laboratory adjustment screw, symbolic metric thread."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts';sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def tangent(x0,h,c,r):
    vx,vz=x0-c,h;d2=vx*vx+vz*vz;root=math.sqrt(d2-r*r)
    return (c+r*r*vx/d2+r*root*vz/d2,r*r*vz/d2-r*root*vx/d2)
def model(path,mutation=None):
    maj=10+.5*(mutation=='thread_major');ch=1+.25*(mutation=='chamfer')
    a=42+(mutation=='thread_end');b=a+4+(mutation=='relief_w');g=59+(mutation=='groove_x');h=g+4+(mutation=='groove_w')
    j=72+(mutation=='shoulder_x');k=80+(mutation=='neck_x')
    plain=10+.5*(mutation=='plain_d');rel=8+.5*(mutation=='relief_d');gr=8.5+.5*(mutation=='groove_d');shoulder=12+.5*(mutation=='shoulder_d')
    s=cq.Solid.makeCone(maj-ch,maj,ch,V(0,0,0),V(1,0,0))
    for o in [cyl(maj,ch,a),cyl(rel,a,b),cyl(plain,b,g),cyl(gr,g,h),cyl(plain,h,j),cyl(shoulder,j,k)]:
        s=s.fuse(o)
    x0=k;w=8+.5*(mutation=='neck_width');t=8+.5*(mutation=='plate_thickness');cx=110+(mutation=='eye_x');r=20+.5*(mutation=='eye_radius')
    qx,qz=tangent(x0,w,cx,r)
    if mutation=='not_tangent':qx-=1
    # Plane XZ, from +Y face to -Y. True circular arc with analytically tangent straight branches.
    eye=(cq.Workplane('XZ',origin=(0,t,0)).moveTo(x0-2,-w).lineTo(x0,-w).lineTo(qx,-qz)
        .threePointArc((cx+r,0),(qx,qz)).lineTo(x0,w).lineTo(x0-2,w).close().extrude(2*t).val())
    s=s.fuse(eye)
    br=15+.5*(mutation=='boss_d');bh=6+(mutation=='boss_h')
    if mutation=='boss_opposite':
        boss=cq.Solid.makeCylinder(br,bh,V(cx,-t,0),V(0,-1,0))
    else:boss=cq.Solid.makeCylinder(br,bh,V(cx,t,0),V(0,1,0))
    if mutation!='boss_missing':s=s.fuse(boss)
    bx=cx+(mutation=='hole_x');bz=1 if mutation=='hole_z' else 0
    bore=cq.Solid.makeCylinder(9+.5*(mutation=='hole_d'),40,V(bx,-20,bz),V(0,1,0))
    s=s.cut(bore).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def end_view(s):
    # A true chamfer rim is deliberately omitted on the axial thread view.
    # Preserve all other visible HLR contours; this circle is the actual end rim.
    g=hlr(s,(-1,0,0),(0,-1,0));candidates=[]
    for i,line in enumerate(g['sharp']):
        if len(line)>32 and max(abs(math.hypot(*p)-9) for p in line)<1e-6 and math.dist(line[0],line[-1])<1e-6:candidates.append(i)
    assert len(candidates)==1,'native chamfer rim authority'
    g['sharp'].pop(candidates[0]);g['suppressed_native_chamfer_rim']={'end_x_mm':0,'radius_mm':9}
    return g
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,2,0,1,(1,0,0)),end_view(s)
if __name__=='__main__':model(ROOT/'SPURV-0231.step')
