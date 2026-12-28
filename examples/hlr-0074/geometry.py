"""Civilian measuring frame adjustable support, six named occurrences, fixed midpoint."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
NAMES={"base":"P1_BASE","slider":"P2_SLIDER","bolt_left":"P3_BOLT_L","bolt_right":"P3_BOLT_R","washer_left":"P4_WASHER_L","washer_right":"P4_WASHER_R"}
def parts(mutation=None):
    b=cq.Solid.makeBox(120,72,18)
    for x,y in R['base']['mount_xy']:b=b.cut(cq.Solid.makeCylinder(4.5,20,cq.Vector(x,y,-1)))
    for x,y in R['base']['thread_xy']:b=b.cut(cq.Solid.makeCylinder(4,13,cq.Vector(x,y,6)))
    b=b.clean()
    s=cq.Solid.makeBox(90,40,10,cq.Vector(15,16,18)).fuse(cq.Solid.makeBox(30,30,24,cq.Vector(45,21,28)))
    for x in (30,90):
        cut=cq.Solid.makeBox(16,9,12,cq.Vector(x-8,31.5,17))
        for xx in (x-8,x+8):cut=cut.fuse(cq.Solid.makeCylinder(4.5,12,cq.Vector(xx,36,17)))
        s=s.cut(cut)
    s=s.clean()
    # Local geometry, instance location independent of shared nominal shape. 
    bolt=cq.Solid.makeCylinder(4,20,cq.Vector(0,0,-20))
    rv=13/math.sqrt(3);points=[(rv*math.cos(math.radians(30+i*60)),rv*math.sin(math.radians(30+i*60))) for i in range(6)]
    head=cq.Workplane("XY").polyline(points).close().extrude(5.3).val()
    bolt=bolt.fuse(head).clean()
    washer=cq.Solid.makeCylinder(8,1.6).cut(cq.Solid.makeCylinder(4.2,3,cq.Vector(0,0,-1))).clean()
    return b,s,bolt,washer
def make_model(path,mutation=None):
    b,s,bolt,washer=parts();a=cq.Assembly(name="SPURV_0074")
    a.add(b,name=NAMES['base'])
    a.add(s,loc=cq.Location(cq.Vector(1 if mutation=='slider_shift' else 0,0,0)),name=NAMES['slider'])
    for side,x in [('left',30),('right',90)]:
        if mutation!='bolt_missing' or side!='right':
            # Rename same-geometry occurrences to invalidate address transfer.
            ns=side
            if mutation=='swap_bolts':ns='right' if side=='left' else 'left'
            a.add(bolt,loc=cq.Location(cq.Vector(x,36,29.6+(1 if mutation=='bolt_lift' and side=='right' else 0))),name=NAMES['bolt_'+ns])
        if mutation!='washer_missing' or side!='right':
            a.add(washer,loc=cq.Location(cq.Vector(x+(.5 if mutation=='washer_shift' and side=='right' else 0),36,28)),name=NAMES['washer_'+side])
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path))
    d={}
    for c in a.children:
        assert not c.children,'unexpected hierarchy'
        assert c.name not in d,'duplicate name'
        d[c.name]=c.toCompound()
    # CadQuery toCompound applies child location; verify actual addresses.
    return a,d
def views(a,d):
    whole=a.toCompound()
    # Full visibility is computed for the entire retained assembly; separate
    # bodies supply independent section loops for hatch policies.
    remain=[];sections={}
    for n,sh in d.items():
        ss=sh.Solids()[0]
        sections[n]=cut_projection(ss,1,36,-1,(1,0,0))
        half=ss.intersect(cq.Solid.makeBox(160,80,100,cq.Vector(-20,36,-10))).clean()
        assert half.isValid() and len(half.Solids())==1
        remain.append(half)
    c=cq.Compound.makeCompound(remain)
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),hlr(c,(0,-1,0),(1,0,0)),sections
if __name__=='__main__':
    make_model(ROOT/'SPURV-0074.step')
    a,d=read_occurrences(ROOT/'SPURV-0074.step')
    for n,s in d.items():
        b=s.BoundingBox();print(n,b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,s.Volume())
