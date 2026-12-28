"""Civil rotational guide plus two symmetric rounded blind underside pockets."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def pocket(x,y,w,h,r,dep):
    z0=-1;z1=dep
    p=box(x-w/2+r,x+w/2-r,y-h/2,y+h/2,z0,z1).fuse(box(x-w/2,x+w/2,y-h/2+r,y+h/2-r,z0,z1))
    for i in (-1,1):
        for j in (-1,1):p=p.fuse(cyl(r,z0,z1,x+i*(w/2-r),y+j*(h/2-r)))
    return p.clean()
def model(path,mutation=None):
    a=45+.5*(mutation=='flange_d');b=24+.5*(mutation=='boss_d');z=12+(mutation=='flange_h');H=50+(mutation=='height');cl=1+.5*(mutation=='flange_chamfer');cu=2+.5*(mutation=='boss_chamfer');rt=14+.5*(mutation=='upper_d');rb=16+.5*(mutation=='lower_d');rr=10+.5*(mutation=='through_d');dz=10+(mutation=='upper_depth');d0=6+(mutation=='lower_depth');ct=1+.5*(mutation=='bore_chamfer')
    poly=[(a-cl,0),(a,cl),(a,z-cl),(a-cl,z),(b,z),(b,H-cu),(b-cu,H),(rt+ct,H),(rt,H-ct),(rt,H-dz),(rr,H-dz),(rr,d0),(rb,d0),(rb,0)]
    s=cq.Workplane('XZ').polyline(poly).close().revolve(360,(0,0),(0,1)).val()
    for side in (-1,1):
        if side==-1 and mutation=='one_pocket':continue
        x=side*(34+(mutation=='pocket_x'))+(1 if side==1 and mutation=='asym_x' else 0)
        y=1 if mutation=='off_axis_y' or side==1 and mutation=='asym_y' else 0
        s=s.cut(pocket(x,y,14+(mutation=='pocket_length'),18+(mutation=='pocket_width'),3+(.5 if mutation=='pocket_radius' else 0),5+(mutation=='pocket_depth')))
    if mutation=="central_ridge":
        for side in (-1,1):
            q=cq.Workplane("XY").polyline([(-4,side*23),(4,side*23),(0,side*28)]).close().extrude(30).val().translate(V(0,0,14))
            s=s.fuse(q)
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0216.step')
