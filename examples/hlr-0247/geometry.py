"""Static civil frame: four nominal named leaves, two shared definitions."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview24-exact/scripts',ROOT.parents[1]/'recovery/preview24-working/scripts',ROOT.parents[1]/'recovery/preview23-exact/scripts') if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def parts(mut=None):
    rail=cq.Solid.makeBox(180,100,6)
    for x in (15,165):rail=rail.cut(cq.Solid.makeCylinder(4+.5*(mut=='rail_hole_d'),8,V(x+(mut=='rail_hole_x'),50,-1)))
    rib=cq.Solid.makeBox(6,260,34)
    for y in (50,210):rib=rib.cut(cq.Solid.makeCylinder(5+.5*(mut=='cross_hole_d'),8,V(-1,y+(mut=='cross_hole_y'),19),V(1,0,0)))
    return rail.clean(),rib.clean()
def make_model(path,mut=None):
    rail,rib=parts(mut);a=cq.Assembly(name='SPURV_0247')
    for n,y in (('P1_RAIL_NEAR',0),('P1_RAIL_FAR',160)):
        if mut=='missing_rail' and y==160:continue
        a.add(rail,loc=cq.Location(V(0,y+(1 if mut=='rail_shift' and y==160 else 0),0)),name=n)
    for n,x in (('P2_CROSS_LEFT',42),('P2_CROSS_RIGHT',132)):
        if mut=='missing_crossbar' and x==132:continue
        if mut=='swap_crossbars':n='P2_CROSS_RIGHT' if x==42 else 'P2_CROSS_LEFT'
        a.add(rib,loc=cq.Location(V(x+(1 if mut=='cross_shift' and x==132 else 0),0,6+(1 if mut=='cross_lift' and x==132 else 0))),name=n)
    if mut=='extra_bead':a.add(cq.Solid.makeBox(1,20,1),loc=cq.Location(V(41,10,6)),name='WELD_FAKE')
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-10.,-10.,-10.];high=[190.,270.,50.]
    if observer==1:high[axis]=coord
    else:low[axis]=coord
    box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
    for n,sh in d.items():
        s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
        if lo+1e-6<coord<hi-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
        rs=s.intersect(box).clean()
        if rs.Solids():remain.extend(rs.Solids())
    assert remain and sec
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound()
    f=hlr(whole,(0,-1,0),(1,0,0));t=hlr(whole,(0,0,1),(1,0,0));b=hlr(whole,(0,0,-1),(1,0,0));r=hlr(whole,(1,0,0),(0,1,0))
    return f,t,b,r,full_cut(d,1,25,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0247.step')
