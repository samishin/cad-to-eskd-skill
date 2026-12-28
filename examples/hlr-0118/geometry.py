"""Civil axial locating pin with hemisphere and a through rounded rectangular window."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);s,g,h,w=[r[k] for k in ('shaft','groove','head','window')]
    changes={'shaft_diameter':(s,'diameter',.3),'shaft_length':(s,'length',.4),'end_chamfer':(s,'end_chamfer',.2),'groove_diameter':(g,'diameter',.3),'groove_position':(g,'start',.4),'groove_width':(g,'width',.3),'groove_radius':(g,'radius',.1),'head_diameter':(h,'diameter',.4),'collar_length':(h,'collar',.4),'window_width':(w,'width',.3),'window_length':(w,'length',.4),'window_position':(w,'start',.4),'corner_radius':(w,'corner_radius',.2)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    rs=s['diameter']/2;ch=s['end_chamfer'];z0=s['length'];z1=z0+h['collar'];rh=h['diameter']/2
    a=cq.Solid.makeCone(rs-ch,rs,ch).fuse(cq.Solid.makeCylinder(rs,z0-ch,cq.Vector(0,0,ch)),cq.Solid.makeCylinder(rh,h['collar'],cq.Vector(0,0,z0)),cq.Solid.makeSphere(rh,cq.Vector(0,0,z1),cq.Vector(0,0,1),0,90,360)).clean()
    zz=g['start'];gw=g['width'];rg=g['diameter']/2
    ring=cq.Solid.makeCylinder(rs+1,gw,cq.Vector(0,0,zz)).cut(cq.Solid.makeCylinder(rg,gw,cq.Vector(0,0,zz)))
    a=a.cut(ring).clean();e=[e for e in a.Edges() if e.geomType()=='CIRCLE' and abs(e.radius()-rg)<1e-6 and min(abs(e.Center().z-zz),abs(e.Center().z-zz-gw))<1e-6];assert len(e)==2
    a=a.fillet(g['radius'],e).clean()
    # Extrusion normal -Y; fillet vertical prism edges before boolean, producing four genuine cylindrical walls.
    cut=cq.Workplane('XY').rect(w['width'],w['length']).extrude(40 if mutation!='blind_window' else 24).edges('|Z').fillet(w['corner_radius']).val().rotate((0,0,0),(1,0,0),90).translate((.4 if mutation=='window_offset' else 0,20,w['start']+w['length']/2))
    if mutation=='window_axis':cut=cut.rotate((0,0,0),(0,0,1),90)
    a=a.cut(cut).clean();assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path));return a
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,2,46,1,(1,0,0));return f,a,b
if __name__=='__main__':make_model(ROOT/'SPURV-0118.step')
