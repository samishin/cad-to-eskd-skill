"""Civil measuring fixture frame: true thin ribs, disconnected cutting planes."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def cyl(r,z0,z1,x,y):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def rib(x,q,w,h,base):
    pts=[(x[0],base),(x[1],base+h),(x[2],base+h),(x[3],base)]
    return cq.Workplane('XZ',origin=(0,q+w/2,0)).polyline(pts).close().extrude(w).val()
def model(path,mutation=None):
    L=120+(mutation=='length');W=82+(mutation=='width');h=12+(mutation=='base_h')
    l=14+(mutation=='left_bridge');r=14+(mutation=='right_bridge');a=14+(mutation=='near_rail');b=16+(mutation=='far_rail')
    s=box(0,L,0,W,0,h).cut(box(l,L-r,a,W-b,-1,h+1))
    v1=[22+(mutation=='r1_start'),40+(mutation=='r1_rise'),68+(mutation=='r1_fall'),92+(mutation=='r1_end')]
    v2=[30+(mutation=='r2_start'),48+(mutation=='r2_rise'),80+(mutation=='r2_fall'),100+(mutation=='r2_end')]
    if mutation!='missing_r1':s=s.fuse(rib(v1,a/2+(mutation=='r1_shift'),4+(mutation=='r1_width'),18+(mutation=='r1_height'),h))
    if mutation!='missing_r2':s=s.fuse(rib(v2,W-b/2+(mutation=='r2_shift'),6+(mutation=='r2_width'),12+(mutation=='r2_height'),h))
    s=s.cut(cyl(4+.5*(mutation=='hole1_d'),-1,h+1,7+(mutation=='hole1_x'),28+(mutation=='hole1_y')))
    x2=113+(mutation=='hole2_x');y2=52+(mutation=='hole2_y')
    s=s.cut(cyl(4+.5*(mutation=='hole2_d'),-1,h+1,x2,y2)).cut(cyl(6+.5*(mutation=='cb_d'),h-4-(mutation=='cb_depth'),h+1,x2,y2))
    if mutation=='no_rear_bridge':s=s.cut(box(L-r,L+1,a,W-b,-1,h+1))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,7,1,(-1,0,0)),cut_projection(s,0,60,-1,(0,-1,0)),cut_projection(s,1,74,-1,(1,0,0)),cut_projection(s,1,52,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0224.step')
