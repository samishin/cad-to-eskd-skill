from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def hole(s,x,y,r,z,h):return s.cut(cq.Solid.makeCylinder(r,h,V(x,y,z)))
def parts(m=None):
    base=box(0,0,0,150,100,12)
    for x,y in ((8,8),(142,8),(8,92),(142,92)):base=hole(base,x+(.6 if m=='base_mount_shift' and (x,y)==(8,8) else 0),y,4,-1,14)
    for x,y in ((131,14),(131,40)):base=hole(base,x,y,2.25 if m!='base_pin_d' else 2.5,-1,14)
    rail=box(0,0,0,130,14,12 if m!='rail_height' else 13)
    a=box(28,12,12,60,42,42).cut(box(27,19.5+(.5 if m=='saddle_a_slot_shift' else 0),11,61,34.5+(.5 if m=='saddle_a_slot_shift' else 0),25 if m!='saddle_a_slot_height' else 26))
    b=box(82,58,12,122,88,48).cut(box(81,65.5,11,123,80.5,25))
    if m!='saddle_b_pocket_missing':b=b.cut(box(90+(.5 if m=='pocket_shift' else 0),64,40,114+(.5 if m=='pocket_shift' else 0),82,49))
    stop=box(115,9,12,138,44,32).cut(box(114,19.5+(.5 if m=='stop_slot_shift' else 0),11,139,34.5+(.5 if m=='stop_slot_shift' else 0),25))
    if m!='stop_ear_missing':stop=stop.fuse(box(126,9 if m!='stop_ear_mirror' else 35,32,138,18 if m!='stop_ear_mirror' else 44,38))
    for x,y in ((131,14),(131,40)):stop=hole(stop,x+(.5 if m=='stop_pin_shift' and y==40 else 0),y,2.25,11,29)
    pin1=cq.Solid.makeCylinder(2,38 if m!='pin_length' else 37)
    pin2=cq.Solid.makeCylinder(2,32)
    return [s.clean() for s in (base,rail,a,b,stop,pin1,pin2)]
def make_model(path,m=None):
    b,r,a,c,s,p,q=parts(m);asm=cq.Assembly(name='SPURV_0268')
    asm.add(b,name='P1_BASE')
    for ns,y in (('NEAR',20),('FAR',66)):
        if m=='rail_missing' and ns=='FAR':continue
        rr=box(0,0,0,130,14,12) if m=='rail_duplicate_definition' and ns=='FAR' else r
        asm.add(rr,loc=cq.Location(V(10,y+(.5 if m=='rail_shift' and ns=='FAR' else 0),12)),name='P2_RAIL_'+ns)
    asm.add(a,name='P4_SADDLE' if m=='swap_saddle_names' else 'P3_SADDLE')
    asm.add(c,name='P3_SADDLE' if m=='swap_saddle_names' else 'P4_SADDLE')
    asm.add(s,loc=cq.Location(V(.5 if m=='stop_shift' else 0,0,0)),name='P5_STOP')
    asm.add(p,loc=cq.Location(V(131+(.5 if m=='pin_shift' else 0),14,0)),name='P6_PIN_LONG')
    if m!='pin_missing':asm.add(q,loc=cq.Location(V(131,40,0)),name='P7_PIN_SHORT' if m!='pin_wrong_name' else 'P7_PIN_OTHER')
    asm.save(str(path),exportType='STEP',mode='default');return asm
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-30.,-30.,-20.];high=[180.,130.,80.]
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
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,27,-1,(1,0,0)),full_cut(d,0,100,1,(0,1,0)),full_cut(d,0,131,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0268.step')
