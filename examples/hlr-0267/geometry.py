from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(r,h,p,d):return cq.Solid.makeCylinder(r,h,V(*p),V(*d))
def ring(r,ri,h,d):return cyl(r,h,(0,0,0),d).cut(cyl(ri,h,(0,0,0),d))
def parts(mut=None):
    base=box(-45,-35,0,45,35,8)
    base=base.fuse(box(-32,-12,8,-24,12,32),box(24,-12,8,32,12,32))
    base=base.cut(cyl(5 if mut!='base_bore' else 5.3,80,(-40,0,24),(1,0,0)))
    link=box(-20,-12,18,20,12,36).fuse(box(-10,-24,34,10,24,38),box(-10,-24,38,10,-17,52),box(-10,17,38,10,24,52))
    link=link.cut(cyl(5,42,(-21,0,24),(1,0,0))).cut(cyl(4 if mut!='upper_bore' else 4.3,50,(0,-25,44),(0,1,0)))
    head=box(-9,-13,39,9,13,60 if mut!='head_height' else 61).cut(cyl(4,28,(0,-14,44),(0,1,0)))
    pinX=cyl(5 if mut!='pin_x_rad' else 4.8,68,(0,0,0),(1,0,0));pinY=cyl(4,52 if mut!='pin_y_length' else 51,(0,0,0),(0,1,0))
    sx=ring(7 if mut!='spacer_x_rad' else 7.3,5,4,(1,0,0));sy=ring(6,4,4,(0,1,0))
    return [s.clean() for s in (base,link,head,pinX,pinY,sx,sy)]
def make_model(path,mut=None):
    b,l,h,px,py,sx,sy=parts(mut);a=cq.Assembly(name='SPURV_0267')
    a.add(b,name='P1_BASE');a.add(l,name='P2_LINK');a.add(h,loc=cq.Location(V(0,0,.4 if mut=='head_shift' else 0)),name='P3_HEAD')
    a.add(px,loc=cq.Location(V(-34,0,24 if mut!='pin_x_axis' else 24.5)),name='P4_PIN_X')
    a.add(py,loc=cq.Location(V(0,-26,44 if mut!='pin_y_axis' else 44.5)),name='P5_PIN_Y')
    for ns,x in [('L',-24),('R',20)]:
        if mut=='spacer_missing' and ns=='R':continue
        n='P6_SPACER_X_'+('R' if ns=='L' else 'L') if mut=='swap_spacers' else 'P6_SPACER_X_'+ns
        a.add(parts()[5] if mut=='duplicate_definition' and ns=='R' else sx,loc=cq.Location(V(x+.3 if mut=='spacer_shift' and ns=='R' else x,0,24)),name=n)
    for ns,y in [('F',-17),('B',13)]:
        a.add(sy,loc=cq.Location(V(0,y,44)),name='P7_SPACER_Y_'+ns)
    if mut=='extra_spacer':a.add(sx,loc=cq.Location(V(20,0,24)),name='P6_SPACER_X_EXTRA')
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-60.,-50.,-5.];high=[60.,50.,70.]
    if observer==1:high[axis]=coord
    else:low[axis]=coord
    bb=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
    for n,sh in d.items():
        s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
        if lo+1e-6<coord<hi-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
        rs=s.intersect(bb).clean()
        if rs.Solids():remain.extend(rs.Solids())
    assert remain and sec
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,0,-1,(1,0,0)),full_cut(d,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0267.step')
