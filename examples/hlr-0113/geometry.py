"""Civil fixture spindle. Actual square and blind axial hole, no load claims."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);j,c,s,g,q,h=[r[k] for k in ('journal','collar','shank','groove','square','center_hole')]
    changes={'journal_diameter':(j,'diameter',.3),'journal_length':(j,'length',.4),'transition_radius':(j,'transition_radius',.3),'end_chamfer':(j,'end_chamfer',.2),'collar_diameter':(c,'diameter',.3),'collar_length':(c,'length',.4),'shank_diameter':(s,'diameter',.3),'shank_length':(s,'length',.4),'groove_diameter':(g,'diameter',.3),'groove_position':(g,'start',.4),'groove_width':(g,'width',.3),'groove_radius':(g,'radius',.1),'square_side':(q,'side',.4),'square_phase':(q,'phase',10),'total_length':(q,'total_length',.4),'bore_diameter':(h,'diameter',.3),'bore_depth':(h,'cylindrical_depth',.4),'tip_depth':(h,'cone_depth',.3)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    z1=j['length'];z2=z1+c['length'];z3=z2+s['length'];L=q['total_length'];rj=j['diameter']/2;rc=c['diameter']/2;rs=s['diameter']/2;rg=g['diameter']/2;zz=g['start'];gw=g['width'];ch=j['end_chamfer']
    a=cq.Solid.makeCone(rj-ch,rj,ch).fuse(cq.Solid.makeCylinder(rj,z1-ch,cq.Vector(0,0,ch)),cq.Solid.makeCylinder(rc,z2-z1,cq.Vector(0,0,z1)),cq.Solid.makeCylinder(rs,z3-z2,cq.Vector(0,0,z2))).clean()
    e=[e for e in a.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-rj)<1e-6 and abs(e.Center().z-z1)<1e-6];assert len(e)==1
    a=a.fillet(j['transition_radius'],e).clean()
    ring=cq.Solid.makeCylinder(rs+1,gw,cq.Vector(0,0,zz)).cut(cq.Solid.makeCylinder(rg,gw,cq.Vector(0,0,zz)))
    a=a.cut(ring).clean();e=[e for e in a.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-rg)<1e-6 and min(abs(e.Center().z-zz),abs(e.Center().z-zz-gw))<1e-6];assert len(e)==2
    a=a.fillet(g['radius'],e).clean()
    box=cq.Workplane('XY').rect(q['side'],q['side']).extrude(L-z3).val().rotate((0,0,0),(0,0,1),q['phase']).translate((0,0,z3));a=a.fuse(box).clean()
    dx=.4 if mutation=='bore_offset' else 0;rr=h['diameter']/2;d=h['cylindrical_depth'];t=h['cone_depth']
    a=a.cut(cq.Solid.makeCylinder(rr,d+1,cq.Vector(dx,0,L-d)),cq.Solid.makeCone(0,rr,t,cq.Vector(dx,0,L-d-t))).clean()
    assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path));return a
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,2,84,1,(1,0,0));return f,a,b
if __name__=='__main__':make_model(ROOT/'SPURV-0113.step')
