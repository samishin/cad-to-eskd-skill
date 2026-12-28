"""SOURCE ONLY. CAD not executed. Authorial civilian teaching geometry."""
from pathlib import Path
import math,json
import cadquery as cq
R=json.loads(Path(__file__).with_name('requirements.json').read_text());V=cq.Vector

def model(path,mut=''):
    box=R['box_mm']; a=R['main']; b=R['blind']; shelf=R['shelf']; s=cq.Solid.makeBox(*box)
    ca=V(*a['entry_center_mm']); ua=V(*a['axis_ratio']).normalized()
    cb=V(*b['entry_center_mm']); ub=V(*b['axis_ratio']).normalized()
    if mut=='equal_volume_main_shift': ca+=V(0,2,0)
    if mut=='equal_volume_blind_shift': cb+=V(3,0,0)
    if mut=='main_mirror': ua=V(3,-1,1).normalized(); ca=V(0,52,20)
    if mut=='blind_mirror': ub=V(0,-1,-3).normalized(); cb=V(64,22,68)
    if mut=='main_wrong_pitch': ua=V(3,1,.8).normalized()
    if mut=='blind_wrong_pitch': ub=V(.25,1,-3).normalized()
    r=a['diameter_mm']/2+(.5 if mut=='main_radius' else 0)
    rr=a['step_diameter_mm']/2+(.5 if mut=='step_radius' else 0)
    h=a['step_station_axial_mm']+(1 if mut=='step_depth' else 0)
    d=90/ua.x
    if mut!='no_main':
        s=s.cut(cq.Solid.makeCylinder(r,d+60,ca-ua*30,ua))
        if mut!='no_step':
            c=ca if mut!='reverse_step' else ca+ua*d
            v=ua if mut!='reverse_step' else -ua
            s=s.cut(cq.Solid.makeCylinder(rr,h+30,c-v*30,v))
    if mut!='no_blind':
        rb=b['diameter_mm']/2+(.5 if mut=='blind_radius' else 0)
        hb=b['bottom_station_axial_mm']+(1 if mut=='blind_depth' else 0)
        s=s.cut(cq.Solid.makeCylinder(rb,hb+30,cb-ub*30,ub))
        if mut=='blind_cone':s=s.cut(cq.Solid.makeCone(rb,0,4,cb+ub*hb,ub))
        if mut=='blind_through':s=s.cut(cq.Solid.makeCylinder(rb,90,cb-ub*30,ub))
    if mut!='no_shelf':
        x,y,z=shelf['removed_box_mm'][1]; y0=64
        z0=56 if mut=='equal_volume_shelf_shift' else 0
        if mut=='shelf_wrong_depth':z+=1
        if mut=='shelf_wrong_length':x+=1
        s=s.cut(cq.Solid.makeBox(x,16,z,V(0,y0,z0)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
if __name__=='__main__': model(Path(__file__).with_name('SPURV-0353.step'))

# Rigid re-expression in section coordinate frames (analytic surfaces retained).
import sys
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
from analytic import A,U,EA,B,W,EB,dot,cross
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
NA=cross(U,EA);NB=EB;YB=cross(NB,W)
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1
 return ss[0].Solids()[0]
def rigid(s,basis):
 t=gp_Trsf();t.SetValues(*(v for r in basis for v in (*r,0.0)))
 return cq.Shape.cast(BRepBuilderAPI_Transform(s.wrapped,t,True).Shape())
def cut(s,which,observer=1,shift=0):
 o,ux,uy,n=(A,U,EA,NA) if which=='A' else (B,W,YB,NB)
 q=rigid(s,(ux,uy,n));r=cut_projection(q,2,dot(n,o)+shift,observer,(1,0,0))
 r.update(origin=o,basis=[ux,uy,n],global_plane_offset=dot(n,o)+shift)
 return r
def views(s):
 return {'F':hlr(s,(0,-1,0),(1,0,0)), 'T':hlr(s,(0,0,1),(1,0,0)),
         'L':hlr(s,(-1,0,0),(0,-1,0)), 'R':hlr(s,(1,0,0),(0,1,0)),
         'aux':hlr(s,tuple(-v for v in U),EA),'A':cut(s,'A'),'B':cut(s,'B')}
# Extra orthogonal projections support actual first-angle layout and two-step auxiliary direction.
N0=(1/math.sqrt(10),-3/math.sqrt(10),0);X0=(3/math.sqrt(10),1/math.sqrt(10),0)
_v0=views
def views(s):
 r=_v0(s);r['bottom']=hlr(s,(0,0,-1),(1,0,0));r['inter']=hlr(s,N0,X0);return r
# The exact entry ellipse is visible from -U (all matter has X>=0);
# its projection in the normal plane is a circle. HLR approximates this particular
# full ring as ~16-sided BSpline output (max radial error ~0.251 mm).
# Replace only the addressed full HLR ring with the actual BRep edge projection;
# the separate radius6 ring and all other visible HLR contours remain unchanged.
def correct_aux_outer(s,g):
 from analytic import A,U,EA,coord
 center=(dot(EA,A),-dot(NA,A));edges=[]
 for e in s.Edges():
  if e.geomType()!='ELLIPSE':continue
  pp=[e.positionAt(i/400).toTuple() for i in range(401)]
  if max(abs(p[0]) for p in pp)<1e-6 and max(abs(coord(p,A,U)[1]-10) for p in pp)<1e-6:edges.append(pp)
 assert len(edges)==1
 exact=[(dot(EA,p),-dot(NA,p)) for p in edges[0]]
 assert max(abs(math.dist(p,center)-10) for p in exact)<1e-6
 candidates=[]
 for group in ('sharp','silhouette'):
  for i,row in enumerate(g[group]):
   if len(row)>100 and math.dist(row[0],row[-1])<.001 and all(9.5<math.dist(p,center)<10.5 for p in row):
    candidates.append((group,i))
 assert len(candidates)==1,('addressed outer ring',candidates)
 group,i=candidates[0];old=g[group][i]
 g[group][i]=exact
 return {'source_world_edge':'actual ELLIPSE X=0, nominal cylindrical R10','old_hlr_max_radial_error_mm':max(abs(math.dist(p,center)-10) for p in old),'new_exact_projected_max_radial_error_mm':max(abs(math.dist(p,center)-10) for p in exact),'source_samples':len(exact),'center':center}
_v1=views
def views(s):
 r=_v1(s);r['aux']['exact_outer_witness']=correct_aux_outer(s,r['aux']);return r
