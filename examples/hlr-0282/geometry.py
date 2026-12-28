"""Civil educational three-support assembly with two distinct nominal spacers."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def wedge(mut=None):
    slopex=.06 if mut!='top_x_slope' else -.06;slopey=.08 if mut!='top_y_slope' else .06
    xy=[(-50,-32.5),(50,-32.5),(50,32.5),(-50,32.5)]
    a=[V(x,y,0) for x,y in xy];b=[V(x,y,15+slopex*x+slopey*y) for x,y in xy]
    rows=[a[::-1],b]+[[a[i],a[(i+1)%4],b[(i+1)%4],b[i]] for i in range(4)]
    faces=[cq.Face.makeFromWires(cq.Wire.makePolygon(q+[q[0]])) for q in rows]
    return cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean()
def parts(mut=None):
    return [box(-55,-40,0,55 if mut!='base_width' else 56,40,8),
            box(-9,-8,0,9,8,34 if mut!='post_l_height' else 33),
            cq.Solid.makeCylinder(9 if mut!='right_post_radius' else 10,42,V(0,0,0),V(0,0,1)),
            box(-8,-10,0,8,10,38),
            box(-9,-8,0,9,8,8 if mut!='spacer_l_height' else 7),
            box(-8,-10,0,8,10,4 if mut!='spacer_back_height' else 5),
            wedge(mut)]
def make_model(path,mut=None):
    a=cq.Assembly(name='SPURV_0282')
    loc=[(0,0,0),(-33,-18,8),(33,-18,8),(0,24,8),(-33,-18,42),(0,24,46),(0,0,50)]
    if mut=='post_back_shift':loc[3]=(0,23,8)
    if mut=='spacer_l_shift':loc[4]=(-33.4,-18,42)
    if mut=='top_gap':loc[6]=(0,0,50.2)
    if mut=='top_overlap':loc[6]=(0,0,49.8)
    if mut=='swap_spacers':loc[4],loc[5]=loc[5],loc[4]
    for i,(p,s,l) in enumerate(zip(R['parts'],parts(mut),loc)):
        if mut=='missing_spacer' and i==5:continue
        n=p['occurrences'][0]
        if mut=='swap_names' and i in (4,5):n=R['parts'][9-i]['occurrences'][0]
        a.add(s,loc=cq.Location(V(*l)),name=n)
    if mut=='extra_post':a.add(parts()[1],loc=cq.Location(V(0,-18,8)),name='EXTRA_POST')
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,observer,xdir):
    normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-60.,-50.,-5.];high=[60.,50.,80.]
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
    whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,-18,-1,(1,0,0)),full_cut(d,0,0,1,(0,1,0)),full_cut(d,2,25,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0282.step')
