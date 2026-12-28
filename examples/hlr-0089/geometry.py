"""Civilian measurement-stop nominal multi-body profile."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
NAMES=['P1_GUIDE','P2_SLIDER','P3_STOP','P4_BOLT_L','P4_BOLT_R']
V=cq.Vector
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def parts(m=None):
    guide=cq.Solid.makeBox(100,60,8).fuse(cq.Solid.makeBox(100,10,14,V(0,0,8))).fuse(cq.Solid.makeBox(100,10,14,V(0,50,8)))
    for x,y in R['guide']['mount_xy']:guide=guide.cut(cyl(3.25,-1,9,x,y+(1 if m=='mount_shift' else 0)))
    for x,y in R['guide']['envelope_hole_xy']:guide=guide.cut(cyl(3,12 if m!='hole_depth' else 13,23,x,y))
    slider=cq.Solid.makeBox(44,38,10,V(28,11,8.5)).fuse(cq.Solid.makeBox(20,20,13.5,V(40,20,18.5)))
    stop=cq.Solid.makeBox(10,60,6,V(15,0,22))
    for x,y in R['guide']['envelope_hole_xy']:stop=stop.cut(cyl(3.3,21,29,x,y))
    r=10/math.sqrt(3);pts=[(r*math.cos(math.radians(30+i*60)),r*math.sin(math.radians(30+i*60))) for i in range(6)]
    bolt=cyl(3,-14,0).fuse(cq.Workplane("XY").polyline(pts).close().extrude(4).val())
    return [s.clean() for s in (guide,slider,stop,bolt)]
def make_model(path,m=None):
    guide,slider,stop,bolt=parts(m);a=cq.Assembly(name='SPURV_0089')
    a.add(guide,name=NAMES[0])
    a.add(slider,loc=cq.Location(V(1 if m=='slider_shift' else 0,0,0)),name=NAMES[1])
    a.add(stop,name=NAMES[2])
    for i,y in enumerate((5,55)):
        if m=='missing' and i:continue
        n=NAMES[3+i] if m!='swap' else NAMES[4-i]
        a.add(bolt,loc=cq.Location(V(20,y,28+(1 if m=='bolt_lift' and i else 0))),name=n)
    a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
    a=cq.Assembly.importStep(str(path));d={}
    for c in a.children:
        assert not c.children and c.name not in d,'unexpected tree'
        d[c.name]=c.toCompound()
    return a,d
def full_cut(d,axis,coord,obs,xdir):
    normal=tuple(obs if k==axis else 0 for k in range(3));remain=[];sec={}
    for n,sh in d.items():
        ss=sh.Solids()[0];b=ss.BoundingBox()
        lo=(b.xmin,b.ymin,b.zmin)[axis];hi=(b.xmax,b.ymax,b.zmax)[axis]
        if lo<coord<hi:
            if not n.startswith('P4_'):sec[n]=cut_projection(ss,axis,coord,obs,xdir)
            if n.startswith('P4_'):
                remain.append(ss);continue
            v=[-10,-10,-10];ext=[130,90,60]
            if obs==-1:v[axis]=coord;ext[axis]=130
            else:ext[axis]=coord-v[axis]
            rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean()
            assert rem.isValid() and rem.Solids()
            remain.extend(rem.Solids())
        elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
    return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
    whole=a.toCompound()
    aa,sa=full_cut(d,0,20,-1,(0,-1,0));bb,sb=full_cut(d,1,30,-1,(1,0,0))
    return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0089.step')
