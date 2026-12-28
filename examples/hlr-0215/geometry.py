"""Civil measuring plate: independent oblique capsules, one nested stepped capsule."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file())
sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(r,z0,z1,x,y):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def capsule(x,y,angle,length,w,z0,z1,square=False):
    a=length/2;r=w/2
    p=box(-a,a,-r,r,z0,z1)
    if square:p=box(-a-r,a+r,-r,r,z0,z1)
    else:p=p.fuse(cyl(r,z0,z1,-a,0)).fuse(cyl(r,z0,z1,a,0)).clean()
    return p.rotate(V(0,0,0),V(0,0,1),angle).translate(V(x,y,0))
def model(path,mutation=None):
    s=box(0,120+(mutation=='length'),0,80+(mutation=='width'),0,28)
    x=32+(mutation=='slot1_shift');y=35+(mutation=='slot1_y');theta=30+2*(mutation=='slot1_angle');l=28+(mutation=='slot1_length')
    s=s.cut(capsule(x,y,theta,l,14+(mutation=='slot1_width'),20-(mutation=='slot1_depth'),30,mutation=='slot1_square'))
    s=s.cut(capsule(x+(mutation=='nested_shift'),y,theta+2*(mutation=='nested_angle'),l+(mutation=='nested_length'),8+(mutation=='nested_width'),14-(mutation=='nested_depth'),30))
    s=s.cut(capsule(90+(mutation=='slot2_shift'),26,-35-2*(mutation=='slot2_angle'),28+(mutation=='slot2_length'),12+(mutation=='slot2_width'),18-(mutation=='slot2_depth'),30,mutation=='slot2_square'))
    s=s.cut(cyl(4+(.5 if mutation=='hole1_d' else 0),-1,29,22+(mutation=='hole1_shift'),68))
    s=s.cut(cyl(5+(.5 if mutation=='hole2_d' else 0),-1,29,61+(mutation=='hole2_shift'),67))
    s=s.cut(cyl(9+(.5 if mutation=='counter_d' else 0),22-(mutation=='counter_depth'),29,61+(mutation=='hole2_shift'),67))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def oblique_cut(s,center,angle):
    v=s.translate(V(-center[0],-center[1],0)).rotate(V(0,0,0),V(0,0,1),-angle)
    return cut_projection(v,1,0,-1,(1,0,0))
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),oblique_cut(s,(32,35),30),oblique_cut(s,(90,26),55),oblique_cut(s,(32,35),120),oblique_cut(s,(41.5,67.5),math.degrees(math.atan2(-1,39)))
if __name__=='__main__':model(ROOT/'SPURV-0215.step')
