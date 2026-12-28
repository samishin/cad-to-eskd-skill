from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def annular(outer,inner,z,h):return cq.Solid.makeCylinder(outer,h,V(0,0,z)).cut(cq.Solid.makeCylinder(inner,h,V(0,0,z)))
def parts(mutation=None):
    base=cq.Solid.makeCylinder(50,18).cut(cq.Solid.makeCylinder(16,11,V(0,0,8))).cut(annular(31,20,14,5))
    base=base.cut(cq.Solid.makeBox(6.4,8.4,4,V(-3.2,34.8+(.5 if mutation=='key_pocket_shift' else 0),15)))
    cover=cq.Solid.makeCylinder(48,8).cut(cq.Solid.makeCylinder(16,8)).cut(annular(31,20,0,2))
    cover=cover.cut(cq.Solid.makeBox(6.4,8.4,3,V(-3.2,34.8,0)))
    for i,(x,y) in enumerate(R['pin']['centres']):
        base=base.cut(cq.Solid.makeCylinder(3.2,11,V(x,y,8+(0.5 if mutation=='socket_floor' and i==0 else 0))))
        cover=cover.cut(cq.Solid.makeCylinder(3.2,8,V(x+(.5 if mutation=='cover_bore_shift' and i==0 else 0),y,0)))
    ring=annular(30.8+(.5 if mutation=='ring_radius' else 0),20.2,0,6+(.5 if mutation=='ring_height' else 0))
    key=cq.Solid.makeBox(6,8,6)
    pin=cq.Solid.makeCylinder(3,17).fuse(cq.Solid.makeCylinder(5,4,V(0,0,17))).clean()
    return [s.clean() for s in (base,cover,ring,key,pin)]
def make_model(path,mutation=None):
    b,c,r,k,p=parts(mutation);a=cq.Assembly(name='SPURV_0246')
    a.add(b,name='P1_BASE')
    a.add(c,loc=cq.Location(V(0,0,18+(.5 if mutation=='cover_lift' else 0))),name='P2_COVER')
    a.add(r,loc=cq.Location(V(.3 if mutation=='ring_shift' else 0,0,14)),name='P3_RING')
    a.add(k,loc=cq.Location(V(-3+(.1 if mutation=='key_clearance_shift' else .5 if mutation=='key_interference' else 0),35 if mutation!='key_wrong_sector' else -43,15)),name='P4_KEY')
    for ns,(x,y) in zip('ABC',R['pin']['centres']):
        if mutation=='pin_missing' and ns=='C':continue
        name='P5_PIN_'+ns
        if mutation=='swap_pins' and ns in ('A','C'):name='P5_PIN_'+('C' if ns=='A' else 'A')
        # same shape object for all normal leaves; duplicate fresh geometry is an identity negative
        pp=parts()[4] if mutation=='duplicate_definition' and ns=='B' else p
        a.add(pp,loc=cq.Location(V(x+(.4 if mutation=='pin_shift' and ns=='B' else 0),y,9+(.5 if mutation=='pin_lift' and ns=='B' else 0))),name=name)
    if mutation=='extra_pin':
        x,y=R['pin']['centres'][0];a.add(p,loc=cq.Location(V(x,y,9)),name='P5_PIN_D')
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={}
    low=[-70.,-70.,-10.];high=[70.,70.,45.]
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
    whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,0,-1,(1,0,0)),full_cut(d,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0246.step')
