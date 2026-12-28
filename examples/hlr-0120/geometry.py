"""Civil manual fixture cam, two exact tangent arcs and two exact straight segments."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);o,p,h,b=[r[k] for k in ('outline','primary_bore','secondary_bore','side_bore')]
    changes={'radius0':(o,'radius0',.4),'radius1':(o,'radius1',.3),'thickness':(o,'thickness',.4),'primary_dia':(p,'diameter',.3),'counterbore_dia':(p,'counterbore',.4),'counterbore_depth':(p,'counterbore_depth',.4),'secondary_dia':(h,'diameter',.3),'side_dia':(b,'diameter',.3),'side_height':(b,'center_z',.4)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    D=o['center1'][0]+(.4 if mutation=='center_distance' else 0);r0=o['radius0'];r1=o['radius1'];H=o['thickness']
    nx=(r0-r1)/D;ny=math.sqrt(1-nx*nx)
    # Upper and lower tangent points in original geometry; deliberately shift only
    # one endpoint for a valid but non-tangent negative.
    a=(r0*nx,r0*ny);d=(r0*nx,-r0*ny);c=(D+r1*nx,-r1*ny);e=(D+r1*nx,r1*ny)
    if mutation=='non_tangent':a=(a[0]+.5,a[1])
    wire=(cq.Workplane('XY').moveTo(*a).threePointArc((-r0,0),d).lineTo(*c).threePointArc((D+r1,0),e).close())
    s=wire.extrude(H).val().clean()
    s=s.cut(cq.Solid.makeCylinder(p['diameter']/2,H+2,cq.Vector(.4 if mutation=='primary_offset' else 0,0,-1)),cq.Solid.makeCylinder(p['counterbore']/2,p['counterbore_depth']+1,cq.Vector(.4 if mutation=='counterbore_offset' else 0,0,H-p['counterbore_depth'])))
    cx=h['center'][0]+(.4 if mutation=='secondary_offset' else 0)
    s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,H+2,cq.Vector(cx,0,-1)))
    start=32 if mutation=='side_blind' else 26;z=b['center_z'];dy=.4 if mutation=='side_offset' else 0
    s=s.cut(cq.Solid.makeCylinder(b['diameter']/2,44-start,cq.Vector(start,dy,z),cq.Vector(1,0,0))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    f=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,2,8,1,(1,0,0));t=hlr(s,(1,0,0),(0,1,0));return f,a,b,t
if __name__=='__main__':make_model(ROOT/'SPURV-0120.step')
