"""Civil inspection plate, opposed true cones and partial top-slot intersection."""
from pathlib import Path
import math,sys,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview24-exact/scripts',ROOT.parents[1]/'recovery/preview24-working/scripts',ROOT.parents[1]/'recovery/preview23-exact/scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mut=None):
    L=126+(mut=='length');W=80+(mut=='width');H=24+(mut=='thickness')
    s=cq.Solid.makeBox(L,W,H)
    x1=42+(mut=='O1_x');y1=28+(mut=='O1_y');x2=94+(mut=='O2_x');y2=57+(mut=='O2_y')
    r1=5+.5*(mut=='O1_minor');r2=6+.5*(mut=='O2_minor');R1=12+.5*(mut=='O1_major');R2=15+.5*(mut=='O2_major')
    a1=90+2*(mut=='O1_angle');a2=120+2*(mut=='O2_angle')
    h1=(R1-r1)/math.tan(math.radians(a1/2));h2=(R2-r2)/math.tan(math.radians(a2/2))
    s=s.cut(cq.Solid.makeCylinder(r1,H+2,V(x1,y1,-1))).cut(cq.Solid.makeCylinder(r2,H+2,V(x2,y2,-1)))
    if mut!='no_O1_cone':
        if mut=='O1_reverse':s=s.cut(cq.Solid.makeCone(R1,r1,h1,V(x1,y1,0)))
        else:s=s.cut(cq.Solid.makeCone(r1,R1,h1,V(x1,y1,H-h1)))
    if mut!='no_O2_cone':
        if mut=='O2_reverse':s=s.cut(cq.Solid.makeCone(r2,R2,h2,V(x2,y2,H-h2)))
        else:s=s.cut(cq.Solid.makeCone(R2,r2,h2,V(x2,y2,0)))
    cy=42+(mut=='slot_y')+5*(mut=='slot_no_overlap');w=10+(mut=='slot_width');rr=w/2;end=70+(mut=='slot_length');cx=end-rr;depth=10+(mut=='slot_depth');z0=H-depth
    cutter=cq.Solid.makeBox(cx+1,w,depth+1,V(-1,cy-rr,z0))
    cutter=cutter.fuse(cq.Solid.makeCylinder(rr,depth+1,V(cx,cy,z0))) if mut!='slot_square' else cutter.fuse(cq.Solid.makeBox(rr,w,depth+1,V(cx,cy-rr,z0)))
    s=s.cut(cutter).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,28,-1,(1,0,0)),cut_projection(s,0,42,1,(0,1,0)),cut_projection(s,0,94,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0244.step')
