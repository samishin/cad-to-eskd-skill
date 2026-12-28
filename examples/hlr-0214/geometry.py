"""Civil demonstration: intersecting two-depth milled grooves and independent bores."""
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
def model(path,mutation=None):
    base=box(0,100+(mutation=='length'),0,70+(mutation=='width'),0,38)
    ya=20+(mutation=='long_shift');ww=16+(mutation=='long_width');z=28-(mutation=='long_depth')
    base=base.cut(box(-1,102,ya,ya+ww,z,40))
    xa=55+(mutation=='cross_shift');w=20+(mutation=='cross_width');y=48+(mutation=='end_center');zc=20-(mutation=='cross_depth')
    t=box(xa,xa+w,-1,y,zc,40)
    t=t.fuse(box(xa,xa+w,y,y+w/2,zc,40) if mutation=='square_end' else cyl(w/2,zc,40,xa+w/2,y)).clean()
    base=base.cut(t)
    x=18+(mutation=='counter_shift');y=54
    base=base.cut(cyl(5+(.5 if mutation=='through_d' else 0),-1,39,x,y))
    base=base.cut(cyl(9+(.5 if mutation=='counter_d' else 0),30-(mutation=='counter_depth'),39,x,y))
    x=88+(mutation=='blind_shift');y=54;d=4+(.5 if mutation=='blind_d' else 0);dep=12+(mutation=='blind_depth');z0=38-dep
    base=base.cut(cyl(d,z0,39,x,y))
    if mutation!='flat_tip':
        angle=118+2*(mutation=='tip_angle');h=d/math.tan(math.radians(angle/2))
        base=base.cut(cq.Solid.makeCone(0,d,h,V(x,y,z0-h)))
    base=base.clean()
    assert base.isValid() and len(base.Solids())==1
    cq.exporters.export(base,str(path));return base
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,54,-1,(1,0,0)),cut_projection(s,0,65,1,(0,1,0)),cut_projection(s,0,35,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0214.step')
