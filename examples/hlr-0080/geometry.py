"""One-sided manual measurement guide roller carriage, six named occurrences."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
NAMES={"base":"P1_BASE","roller":"P2_ROLLER","axle":"P3_AXLE","spacer":"P4_SPACER","bearing_left":"P5_BEARING_L","bearing_right":"P5_BEARING_R"}
V=cq.Vector;XD=V(1,0,0)
def cyl(r,x0,x1,y=36,z=30):return cq.Solid.makeCylinder(r,x1-x0,V(x0,y,z),XD)
def parts(mutation=None):
    base=cq.Solid.makeBox(12,72,60)
    for y,z in R['base']['mount_yz']:base=base.cut(cyl(3.5,-1,13,y,z))
    base=base.cut(cyl(5,2 if mutation=="bottom_touch" else 1,13)).clean()
    roller=cyl(23,16,44).cut(cyl(12,15,45)).cut(cyl(16,15,26)).cut(cyl(16,34,45)).clean()
    axle=cyl(5,2,12).fuse(cyl(8,12,16)).fuse(cyl(6,16,44)).fuse(cyl(8,44,46))
    # Custom wrench hex integral to axle, not a standardized bolt model.
    r=17/math.sqrt(3);points=[(36+r*math.cos(math.radians(30+i*60)),30+r*math.sin(math.radians(30+i*60))) for i in range(6)]
    # Plane YZ means local x->+Y and y->+Z, normal +X.
    head=cq.Workplane("YZ",origin=(46,0,0)).polyline(points).close().extrude(5).val()
    axle=axle.fuse(head).clean()
    spacer=cyl(8,26,34).cut(cyl(6,25,35)).clean()
    # Local bearing envelope at x0=0, y=z=0, instance placement via XCAF.
    bearing=cyl(16,0,10,0,0).cut(cyl(6,-1,11,0,0)).clean()
    return base,roller,axle,spacer,bearing
def make_model(path,mutation=None):
    base,roller,axle,spacer,bearing=parts(mutation)
    a=cq.Assembly(name="SPURV_0080")
    a.add(base,name=NAMES['base'])
    a.add(roller,loc=cq.Location(V(1 if mutation=='roller_shift' else 0,0,0)),name=NAMES['roller'])
    a.add(axle,name=NAMES['axle'])
    if mutation!='spacer_missing':a.add(spacer,loc=cq.Location(V(1 if mutation=='spacer_shift' else 0,0,0)),name=NAMES['spacer'])
    for side,x in [('left',16),('right',34)]:
        if mutation=='bearing_missing' and side=='right':continue
        ns=side
        if mutation=='swap_bearings':ns='right' if side=='left' else 'left'
        a.add(bearing,loc=cq.Location(V(x+(1 if mutation=='bearing_shift' and side=='right' else 0),36,30)),name=NAMES['bearing_'+ns])
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children,'unexpected hierarchy'
        assert c.name not in d,'duplicate name'
        d[c.name]=c.toCompound()
    return a,d
def views(a,d):
    whole=a.toCompound()
    remain=[];sections={}
    for n,sh in d.items():
        ss=sh.Solids()[0]
        sections[n]=cut_projection(ss,1,36,-1,(1,0,0))
        half=ss.intersect(cq.Solid.makeBox(100,80,100,V(-20,36,-10))).clean()
        assert half.isValid() and len(half.Solids())==1
        remain.append(half)
    c=cq.Compound.makeCompound(remain)
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(1,0,0),(0,1,0)),hlr(c,(0,-1,0),(1,0,0)),sections
if __name__=='__main__':
    make_model(ROOT/'SPURV-0080.step')
    a,d=read_occurrences(ROOT/'SPURV-0080.step')
    for n,s in d.items():
        b=s.BoundingBox();print(n,b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,s.Volume())
    for q in views(a,d)[:3]:print({k:len(v) for k,v in q.items()})
