from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def parts(m=None):
    base=box(0,0,0,121 if m=='base_length' else 120,81 if m=='base_width' else 80,18)
    base=base.cut(cq.Solid.makeCylinder(3.25 if m=='hole1_d' else 3,20,V(9.5 if m=='hole1_shift' else 9,9,-1)))
    base=base.cut(cq.Solid.makeCylinder(4.25 if m=='hole2_d' else 4,20,V(111,70.5 if m=='hole2_shift' else 71,-1)))
    top=box(0,0,0,45,30,12)
    if m!='top_relief_missing':top=top.cut(box(-1,-1,7.5 if m=='top_relief_depth' else 7,10.5 if m=='top_relief_x' else 10,8,13))
    bottom=box(0,0,0,38,38,8)
    if m!='bottom_relief_missing':
        x=12.5 if m=='bottom_relief_shift' else 12
        bottom=bottom.cut(box(x,10,-1,x+16,28,4.5 if m=='bottom_relief_depth' else 4))
    return [s.clean() for s in (base,top,bottom)]
def make_model(path,m=None):
    b,t,bt=parts(m);asm=cq.Assembly(name='SPURV_0281')
    asm.add(b,name='P1_BASE')
    n2='P3_BOTTOM_INSERT' if m=='swap_names' else 'P2_TOP_INSERT'
    n3='P2_TOP_INSERT' if m=='swap_names' else 'P3_BOTTOM_INSERT'
    if m!='top_missing':
        z=18.2 if m=='top_gap' else (17.8 if m=='top_overlap' else 18)
        asm.add(t,loc=cq.Location(V(15.5 if m=='top_shift_x' else 15,12.5 if m=='top_shift_y' else 12,z)),name=n2)
    if m!='bottom_missing':
        z=-8.2 if m=='bottom_gap' else (-7.8 if m=='bottom_overlap' else -8)
        asm.add(bt,loc=cq.Location(V(70.5 if m=='bottom_shift_x' else 70,28.5 if m=='bottom_shift_y' else 28,z)),name=n3)
    if m=='extra_occurrence':asm.add(bt,loc=cq.Location(V(5,35,-8)),name='P4_EXTRA')
    asm.save(str(path),exportType='STEP',mode='default');return asm
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-30.,-30.,-30.];high=[150.,110.,60.]
    if observer==1:high[axis]=coord
    else:low[axis]=coord
    box0=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
    for n,sh in d.items():
        s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
        if lo+1e-6<coord<hi-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
        rs=s.intersect(box0).clean()
        if rs.Solids():remain.extend(rs.Solids())
    assert remain and sec
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound()
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,32,-1,(1,0,0)),full_cut(d,0,40,1,(0,1,0)),full_cut(d,0,90,-1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0281.step')
