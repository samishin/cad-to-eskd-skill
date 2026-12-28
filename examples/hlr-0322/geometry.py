"""Civil educational two dissimilar bushing groups on common plate; no functional fit."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
L=(-29,-10);Q=(28,12)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0),V(0,0,1))
def ring(ro,ri,z0,z1):return cyl(ro,z0,z1).cut(cyl(ri,z0-1,z1+1)).clean()
def pad(w,h,t,r):return box(-w/2,-h/2,0,w/2,h/2,t).cut(cyl(r,-1,t+1)).clean()
def parts(mut=None):
    base=box(-60,-40,0,60 if mut!='base_length' else 61,40,10).cut(cyl(12 if mut!='base_left_bore' else 13,-1,11,*L)).cut(cyl(9 if mut!='base_right_bore' else 8.5,-1,11,*Q)).clean()
    leftpad=pad(38,36,5 if mut!='left_pad_height' else 6,12)
    out=cyl(12,0,15).fuse(cyl(18 if mut!='sleeve_flange' else 17,15,19)).fuse(cyl(12,19,33)).cut(cyl(8, -1,23 if mut!='sleeve_step' else 24)).cut(cyl(10,23 if mut!='sleeve_step' else 24,34)).clean()
    inner=cyl(8,0,6 if mut!='insert_step' else 5).fuse(cyl(10,6 if mut!='insert_step' else 5,16)).cut(cyl(5 if mut!='inner_bore' else 4,-1,17)).clean()
    rightpad=pad(34,36,7 if mut!='right_pad_height' else 8,9)
    tube=ring(9 if mut!='tube_outside' else 8.8,4.5,0,40 if mut!='tube_height' else 39)
    low=ring(15,9,0,4 if mut!='ring_low_height' else 5)
    up=ring(13 if mut!='ring_up_dia' else 14,9,0,6 if mut!='ring_up_height' else 5)
    if mut=='equal_rings':up=low
    return [base,leftpad,out,inner,rightpad,tube,low,up]
def make_model(path,mut=None):
    a=cq.Assembly(name='SPURV_0322')
    loc=[(0,0,0),(*L,10),(*L,0),(*L,17),(*Q,10),(*Q,0),(*Q,17),(*Q,21)]
    if mut=='insert_gap':loc[3]=(*L,17.2)
    if mut=='insert_overlap':loc[3]=(*L,16.8)
    if mut=='ring_gap':loc[7]=(*Q,21.2)
    if mut=='ring_overlap':loc[7]=(*Q,20.8)
    if mut=='swap_rings':loc[6],loc[7]=loc[7],loc[6]
    if mut=='tube_shift':loc[5]=(Q[0]+.2,Q[1],0)
    if mut=='group_swap':loc[2],loc[5]=loc[5],loc[2]
    if mut=='pad_left_shift':loc[1]=(L[0],L[1]+.3,10)
    pp=parts(mut)
    for i,(p,s,l) in enumerate(zip(R['parts'],pp,loc)):
        if mut=='missing_ring' and i==7:continue
        n=p['occurrences'][0]
        if mut=='swap_ring_names' and i in (6,7):n=R['parts'][13-i]['occurrences'][0]
        a.add(s,loc=cq.Location(V(*l)),name=n)
    if mut=='extra_ring':a.add(pp[7],loc=cq.Location(V(*Q,27)),name='EXTRA_RING')
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-66.,-46.,-5.];high=[66.,46.,50.]
    if observer==1:high[axis]=coord
    else:low[axis]=coord
    bb=box(*low,*high)
    for n,sh in d.items():
        s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
        if lo+1e-6<coord<hi-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
        rs=s.intersect(bb).clean()
        if rs.Solids():remain.extend(rs.Solids())
    assert remain and sec
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound()
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,-10,-1,(1,0,0)),full_cut(d,1,12,1,(-1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0322.step')
