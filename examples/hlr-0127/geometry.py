"""Civil educational guide sleeve with actual round-section helical lubricant channel."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,g,h=[r[k] for k in ('body','groove','radial_hole')]
    changes={'body_dia':(b,'diameter',.3),'body_length':(b,'length',.4),'seat_dia':(b,'seat_diameter',.3),'seat_length':(b,'seat_length',.4),'bore_dia':(b,'bore_diameter',.3),'pitch':(g,'pitch',.5),'groove_start':(g,'start_z',.4),'groove_height':(g,'height',.5),'tool_radius':(g,'tool_radius',.15),'groove_phase':(g,'phase_deg',10),'groove_radial_offset':(g,'centerline_radius',.2),'hole_dia':(h,'diameter',.3),'hole_z':(h,'z',.4)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    rb=b['diameter']/2;rs=b['seat_diameter']/2;L=b['length'];L1=L+b['seat_length'];center=g['centerline_radius'];z0=g['start_z'];pitch=g['pitch'];height=g['height'];rr=g['tool_radius']
    s=cq.Solid.makeCylinder(rb,L).fuse(cq.Solid.makeCylinder(rs,L1-L,cq.Vector(0,0,L))).cut(cq.Solid.makeCylinder(b['bore_diameter']/2,L1+2,cq.Vector(0,0,-1))).clean()
    left=mutation=='wrong_hand';helix=cq.Wire.makeHelix(pitch,height,center,center=(0,0,z0),lefthand=left)
    tangent=cq.Vector(0,(-1 if left else 1)*2*math.pi*center,pitch).normalized()
    pl=cq.Plane(origin=(center,0,z0),xDir=(1,0,0),normal=tangent)
    tool=cq.Workplane(pl).circle(rr).sweep(helix,isFrenet=True).val()
    if g['phase_deg']:tool=tool.rotate((0,0,0),(0,0,1),g['phase_deg'])
    assert tool.isValid() and len(tool.Solids())==1,'helical sweep invalid'
    s=s.cut(tool).clean();assert s.isValid() and len(s.Solids())==1,'helical boolean invalid'
    direction=cq.Vector(1,0,0) if mutation!='hole_axis' else cq.Vector(0,1,0)
    base=cq.Vector(0,0,h['z'])
    if mutation=='hole_offset':base=cq.Vector(0,.4,h['z'])
    if mutation=='hole_blind':base=cq.Vector(12,0,h['z'])
    s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,20,base,direction)).clean()
    assert s.isValid() and len(s.Solids())==1,'radial hole invalid'
    cq.exporters.export(s,str(path));return s
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));t=hlr(s,(0,0,-1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));back=hlr(s,(0,1,0),(-1,0,0));return f,t,a,back
if __name__=='__main__':make_model(ROOT/'SPURV-0127.step')
