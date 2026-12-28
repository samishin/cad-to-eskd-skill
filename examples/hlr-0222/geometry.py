"""Civil conveyor gauge roller: true torus, three cones, indexed flats."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def model(path,mutation=None):
    L=60+(mutation=='length');x10=10+(mutation=='left_cone_start');x16=16+(mutation=='left_cone_end');x18=18+(mutation=='torus_start');x30=30+(mutation=='flange_end');x44=44+(mutation=='right_cone_start');x52=52+(mutation=='right_cone_end')
    rc=22+.5*(mutation=='left_collar_d');rl=28+.5*(mutation=='land_d');rf=36+.5*(mutation=='flange_d');rr=30+.5*(mutation=='rolling_d');re=24+.5*(mutation=='right_collar_d');tr=6+.5*(mutation=='torus_r')
    cb=13+.5*(mutation=='left_cb_d');cbd=5+(mutation=='left_cb_depth');rb=10+.5*(mutation=='bore_d');rrb=14+.5*(mutation=='right_bore_d');x34=34+(mutation=='inner_cone_start');x40=40+(mutation=='inner_cone_end')
    w=cq.Workplane('XY').moveTo(0,rc).lineTo(x10,rc).lineTo(x16,rl).lineTo(x18,rl)
    if mutation=='straight_torus':w=w.lineTo(x18+tr,rl+tr)
    else:w=w.threePointArc((x18+tr/math.sqrt(2),rl+tr-tr/math.sqrt(2)),(x18+tr,rl+tr))
    w=w.lineTo(x18+tr,rf).lineTo(x30,rf).lineTo(x30,rr).lineTo(x44,rr).lineTo(x52,re).lineTo(L,re)
    w=w.lineTo(L,rrb).lineTo(x40,rrb).lineTo(x34,rb).lineTo(cbd,rb).lineTo(cbd,cb).lineTo(0,cb).close()
    s=w.revolve(360,(0,0),(1,0)).val()
    z=100
    a=17+(mutation=='flat1_offset');b=15+(mutation=='flat2_offset');l1=8+(mutation=='flat1_length');l2=8+(mutation=='flat2_length')
    s=s.cut(box(-1,l1,a,100,-z,z)).cut(box(-1,l2,-100,-b,-z,z))
    d=21+(mutation=='flat3_offset');l3=6+(mutation=='flat3_length');ang=45+5*(mutation=='flat3_angle')
    p=box(L-l3,L+1,d,100,-z,z).rotate(V(0,0,0),V(1,0,0),ang)
    s=s.cut(p).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0222.step')
