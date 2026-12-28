"""Parametric two-keyway stepped shaft reference; no derivation of tolerances from geometry."""
from pathlib import Path
import math,json,copy
import cadquery as cq
from projection import section,loops,sample,visible_edges
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def nrm(a):
    t=math.radians(a);return (0,math.cos(t),math.sin(t))
def tan(a):
    t=math.radians(a);return (0,-math.sin(t),math.cos(t))
def v(x,u,t,a):
    n=nrm(a);e=tan(a);return cq.Vector(x,u*n[1]+t*e[1],u*n[2]+t*e[2])
def make_model(path, mutation=None):
    spec=copy.deepcopy(R); A,B=spec['keyways'];s1,s2=spec['steps']
    if mutation=='mirrored':B['angle']=-67
    if mutation=='axial_shift':B['start']+=.3
    if mutation=='depth_shift':B['depth']-=.3
    if mutation=='wrong_width':B['width']=8
    if mutation=='wrong_radius':B['radius']=.2
    if mutation=='wrong_step':s1['diameter']=30.001
    r1,r2=s1['diameter']/2,s2['diameter']/2
    profile=[(0,0),(0,r1-1),(1,r1),(45,r1),(45,r2-.4),(45.4,r2),(89,r2),(90,r2-1),(90,0)]
    solid=cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0)).val()
    for k,st in zip(spec['keyways'],spec['steps']):
        floor=st['diameter']/2-k['depth']
        plane=cq.Plane(origin=(0,floor,0),xDir=(1,0,0),normal=(0,1,0))
        c=(cq.Workplane(plane).center(k['start']+k['length']/2,0).slot2D(k['length'],k['width']).extrude(12).val())
        ed=[e for e in c.Edges() if abs(e.BoundingBox().ymin-floor)<1e-6 and abs(e.BoundingBox().ymax-floor)<1e-6]
        assert len(ed)==4,[(x.geomType(),x.Length()) for x in ed]
        c=c.fillet(k['radius'],ed).rotate((0,0,0),(1,0,0),k['angle'])
        solid=solid.cut(c)
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
if __name__=='__main__':
    s=make_model(ROOT/'SPURV-0061.step')
    s=cq.importers.importStep(str(ROOT/'SPURV-0061.step')).val()
    print('volume',s.Volume(),'faces',len(s.Faces()))
    for k in R['keyways']:
        sec=section(s,(k['section_x'],0,0),(1,0,0))
        print(k['id'],len(sec),[(e.geomType(),round(e.Length(),3)) for e in sec],list(map(len,loops(sec))))
    for f in s.Faces():
        p=f.Center();b=f.BoundingBox()
        print(f.geomType(),tuple(round(j,4) for j in (p.x,p.y,p.z,b.xmin,b.xmax)),f.Area())
