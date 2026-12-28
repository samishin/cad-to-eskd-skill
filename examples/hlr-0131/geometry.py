"""Civil educational semi-tubular stepped rivet, nominal pre-upset."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);s,n,h,b=[r[k] for k in ('stem','neck','head','blind_hole')]
    changes={'stem_dia':(s,'diameter',.2),'stem_length':(s,'length',.3),'end_chamfer':(s,'end_chamfer',.1),'shoulder_radius':(s,'shoulder_radius',.1),'neck_dia':(n,'diameter',.2),'neck_length':(n,'length',.3),'underhead_radius':(n,'underhead_radius',.1),'head_radius':(h,'spherical_radius',.2),'cap_height':(h,'cap_height',.2),'rim_height':(h,'rim_height',.2),'hole_dia':(b,'diameter',.15),'hole_depth':(b,'cylindrical_depth',.3),'entry_chamfer':(b,'entry_chamfer',.1),'bottom_radius':(b,'spherical_bottom_radius',.15)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    z1=s['length'];z2=z1+n['length'];z3=z2+h['rim_height'];r0=s['diameter']/2;r1=n['diameter']/2;R0=h['spherical_radius'];cap=h['cap_height'];rh=math.sqrt(2*R0*cap-cap*cap);zc=z3+cap-R0;ch=s['end_chamfer']
    a=cq.Solid.makeCone(r0-ch,r0,ch).fuse(cq.Solid.makeCylinder(r0,z1-ch,cq.Vector(0,0,ch)),cq.Solid.makeCylinder(r1,z2-z1,cq.Vector(0,0,z1)),cq.Solid.makeCylinder(rh,z3-z2,cq.Vector(0,0,z2)),cq.Solid.makeSphere(R0,cq.Vector(0,0,zc),cq.Vector(0,0,1),math.degrees(math.asin((R0-cap)/R0)),90,360)).clean()
    e=[e for e in a.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-r0)<1e-6 and abs(e.Center().z-z1)<1e-6];assert len(e)==1;a=a.fillet(s['shoulder_radius'],e).clean()
    e=[e for e in a.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-r1)<1e-6 and abs(e.Center().z-z2)<1e-6];assert len(e)==1;a=a.fillet(n['underhead_radius'],e).clean()
    rr=b['diameter']/2;d=b['cylindrical_depth'];rbot=b['spherical_bottom_radius'];ce=b['entry_chamfer'];dx=.2 if mutation=='hole_offset' else 0
    cylinder=cq.Solid.makeCylinder(rr,d-ce,cq.Vector(dx,0,ce))
    entry=cq.Solid.makeCone(rr+ce,rr,ce,cq.Vector(dx,0,0))
    bottom=cq.Solid.makeSphere(rbot,cq.Vector(dx,0,d),cq.Vector(0,0,1),0,90,360) if mutation!='flat_bottom' else cq.Solid.makeCylinder(rr,rbot,cq.Vector(dx,0,d))
    a=a.cut(cylinder.fuse(entry,bottom).clean()).clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path));return a
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));t=hlr(s,(0,0,-1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));return f,t,a
if __name__=='__main__':make_model(ROOT/'SPURV-0131.step')
