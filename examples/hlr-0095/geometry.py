"""Civil educational internal full-length parallel-flank spline sleeve, exact BRep."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,p=r['body'],r['splines'];off=(0,0)
    if mutation=='outer_diameter':b['large_diameter']+=.4
    if mutation=='journal_diameter':b['journal_diameter']+=.3
    if mutation=='length':b['length']+=.5
    if mutation=='shoulder':b['shoulder']+=.4
    if mutation=='large_chamfer':b['chamfer_large']+=.3
    if mutation=='small_chamfer':b['chamfer_small']+=.3
    if mutation=='land_diameter':p['land_diameter']+=.3
    if mutation=='root_diameter':p['root_diameter']+=.3
    if mutation=='slot_width':p['groove_width']+=.2
    if mutation=='slot_count':p['count']-=1
    if mutation=='slot_phase':p['phase']+=2
    if mutation=='slot_step':p['angular_step']+=.3
    if mutation=='offset':off=(.4,0)
    h,z=b['length'],b['shoulder'];ro,rj=b['large_diameter']/2,b['journal_diameter']/2;c0,c1=b['chamfer_large'],b['chamfer_small']
    # actual cones, cylinders and annular shoulder; no cosmetic thread or spline.
    s=cq.Solid.makeCone(ro-c0,ro,c0).fuse(cq.Solid.makeCylinder(ro,z-c0,cq.Vector(0,0,c0)))
    s=s.fuse(cq.Solid.makeCylinder(rj,h-z-c1,cq.Vector(0,0,z)),cq.Solid.makeCone(rj,rj-c1,c1,cq.Vector(0,0,h-c1)))
    ri,rr,w=p['land_diameter']/2,p['root_diameter']/2,p['groove_width']
    void=cq.Solid.makeCylinder(ri,h+2,cq.Vector(0,0,-1))
    cap=cq.Solid.makeCylinder(rr,h+2,cq.Vector(0,0,-1))
    for k in range(p['count']):
        angle=p['phase']+k*p['angular_step']
        if mutation=='one_slot_phase' and k==3:angle+=2
        width=w+.3 if mutation=='one_slot_width' and k==3 else w
        z0=4 if mutation=='blind_one_slot' and k==2 else -1
        box=cq.Solid.makeBox(rr-ri+3,width,h+2,cq.Vector(ri-1,-width/2,z0)).rotate((0,0,0),(0,0,1),angle)
        void=void.fuse(box.intersect(cap))
    s=s.cut(void.translate(cq.Vector(*off,0))).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0095.step')
