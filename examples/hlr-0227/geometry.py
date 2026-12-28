"""Static civilian measuring fixture: explicit nominal occurrences, genuine BRep."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def hole(s,x,y,r,z,h):return s.cut(cq.Solid.makeCylinder(r,h,V(x,y,z)))
def parts(mutation=None):
    base=cq.Solid.makeBox(120,72,12).cut(cq.Solid.makeBox(40,32,14,V(40+(1 if mutation=='base_window_shift' else 0),20,-1)))
    for x,y in R['base']['mount_centres']:
        base=hole(base,x,y,4,-1,14);base=hole(base,x,y,7,8,5)
    pad=cq.Solid.makeBox(24,32,4)
    left=cq.Solid.makeBox(20,28,34,V(18,22,16)).cut(cq.Solid.makeBox(6,12,16,V(17,30+(1 if mutation=='left_recess_shift' else 0),22))) # exterior recess, does not touch pin bores
    right=cq.Solid.makeBox(22,32,34,V(82,20,16)).cut(cq.Solid.makeBox(5,14,12,V(100,29+(1 if mutation=='right_recess_shift' else 0),25)))
    bridge=cq.Solid.makeBox(86,32,10,V(18,20,50)).cut(cq.Solid.makeBox(20,24,12,V(46+(1 if mutation=='bridge_window_shift' else 0),24,49)))
    bridge=hole(bridge,75,36,4,49,12)
    for x,y in R['pin_centres']:
        if x<50:left=hole(left,x,y,2.7,44,7)
        else:right=hole(right,x,y,2.7,44,7)
        bridge=hole(bridge,x,y,2.7,49,12)
    if mutation=='extra_hole':bridge=hole(bridge,72,27,2,49,12)
    pin=cq.Solid.makeCylinder(2.5,16)
    return [s.clean() for s in (base,pad,left,right,bridge,pin)]
def make_model(path,mutation=None):
    b,p,l,r,t,pin=parts(mutation);a=cq.Assembly(name="SPURV_0227")
    a.add(b,name='P1_BASE')
    for ns,x in (('L',16),('R',80)):
        if mutation!='pad_missing' or ns!='R':
            a.add(p,loc=cq.Location(V(x+(1 if mutation=='pad_shift' and ns=='R' else 0),20,12)),name='P2_PAD_'+ns)
    a.add(l,name='P3_POST_L');a.add(r,name='P4_POST_R')
    a.add(t,loc=cq.Location(V(0,0,1 if mutation=='bridge_lift' else 0)),name='P5_BRIDGE')
    for i,(x,y) in enumerate(R['pin_centres']):
        ns=('L1','L2','R1','R2')[i]
        if mutation=='pin_missing' and ns=='R2':continue
        if mutation=='swap_pins' and ns in ('L1','R1'):ns='R1' if ns=='L1' else 'L1'
        a.add(pin,loc=cq.Location(V(x+(.5 if mutation=='pin_shift' and ns=='R2' else 0),y,44+(1 if mutation=='pin_lift' and ns=='R2' else 0))),name='P6_PIN_'+ns)
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={}
    low=[-30.,-30.,-20.];high=[160.,120.,100.]
    if observer==1:high[axis]=coord
    else:low[axis]=coord
    box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
    for n,sh in d.items():
        s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
        if lo+1e-6<coord<hi-1e-6:
            sec[n]=cut_projection(s,axis,coord,observer,xdir)
        rs=s.intersect(box).clean()
        if rs.Solids():remain.extend(rs.Solids())
    assert remain and sec
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound()
    f=hlr(whole,(0,-1,0),(1,0,0));t=hlr(whole,(0,0,1),(1,0,0))
    return f,t,full_cut(d,1,28,-1,(1,0,0)),full_cut(d,0,93,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0227.step')
