"""Civilian educational measuring spindle, two true internal cones."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts';sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def model(path,mutation=None):
    vals=[0,28+(mutation=='x28'),52+(mutation=='x52'),88+(mutation=='x88'),132+(mutation=='x132'),160+(mutation=='length')]
    radii=[22+.5*(mutation=='d44'),19+.5*(mutation=='d38_l'),24+.5*(mutation=='d48'),19+.5*(mutation=='d38_r'),21+.5*(mutation=='d42')]
    gg=[(34+(mutation=='g1_x'),5+(mutation=='g1_width'),16+.5*(mutation=='g1_d')),(101+(mutation=='g2_x'),6+(mutation=='g2_width'),15+.5*(mutation=='g2_d'))]
    pieces=[cyl(radii[i],vals[i],vals[i+1]) for i in [0,2,4]]
    for i,(a,w,r) in zip((1,3),gg):
        pieces += [cyl(radii[i],vals[i],a),cyl(r,a,a+w),cyl(radii[i],a+w,vals[i+1])]
    s=pieces[0]
    for q in pieces[1:]:s=s.fuse(q)
    bore=6+.5*(mutation=='bore_d')
    s=s.cut(cyl(bore,-1,vals[-1]+1))
    ll=40+(mutation=='left_length');rl=48+(mutation=='right_length')
    lr=16+.5*(mutation=='left_d');rr=14+.5*(mutation=='right_d')
    if mutation=='swapped_cones':ll,rl,lr,rr=rl,ll,rr,lr
    s=s.cut(cq.Solid.makeCone(lr,bore,ll,V(0,0,0),V(1,0,0)))
    s=s.cut(cq.Solid.makeCone(rr,bore,rl,V(vals[-1],0,0),V(-1,0,0)))
    a=70+(mutation=='g3_x');w=6+(mutation=='g3_width')
    if mutation!='g3_omitted':s=s.cut(cyl(9+.5*(mutation=='g3_d'),a,a+w))
    a=58+(mutation=='flat_x');w=26+(mutation=='flat_width');z=20+(mutation=='flat_z')
    s=s.cut(cq.Solid.makeBox(w,60,30,V(a,-30,-z-30 if mutation=='flat_mirrored' else z)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,73,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0235.step')
