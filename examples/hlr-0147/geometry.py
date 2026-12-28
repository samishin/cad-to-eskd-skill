"""Civil educational castellated nut, no load or retention claims."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);h,c,b=[r[k] for k in ('hex','crown','bore')]
    changes={'hex_s':(h,'across_flats',.5),'hex_h':(h,'height',.5),'crown_d':(c,'diameter',.5),'height':(c,'total_height',.5),'slot_width':(c,'slot_width',.5),'slot_depth':(c,'slot_depth',.5),'slot_count':(c,'count',-1),'slot_phase':(c,'first_angle_deg',3),'slot_pitch':(c,'pitch_angle_deg',1),'clearance':(b,'clearance_d',.5),'step_z':(b,'step_z',.5),'minor':(b,'symbolic_minor_d',.5),'chamfer':(b,'entry_chamfer',.2)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    rr=h['across_flats']/math.sqrt(3);pts=[(rr*math.cos(math.radians(30+j*60)),rr*math.sin(math.radians(30+j*60))) for j in range(6)]
    s=cq.Workplane('XY').polyline(pts).close().extrude(h['height']).val()
    H=c['total_height'];s=s.fuse(cq.Solid.makeCylinder(c['diameter']/2,H-h['height'],cq.Vector(0,0,h['height'])))
    for j in range(c['count']):
        wd=c['slot_width']+(.5 if mutation=='one_wide' and j==2 else 0);dep=c['slot_depth']+(.5 if mutation=='one_deep' and j==1 else 0)
        q=cq.Solid.makeBox(20,wd,dep,cq.Vector(0,-wd/2,H-dep)).rotate((0,0,0),(0,0,1),c['first_angle_deg']+c['pitch_angle_deg']*j)
        s=s.cut(q)
    r0=b['symbolic_minor_d']/2;z=b['step_z'];ch=b['entry_chamfer'];offset=.3 if mutation=='offset_bore' else 0
    s=s.cut(cq.Solid.makeCylinder(r0,z,cq.Vector(offset,0,0)),cq.Solid.makeCone(r0+ch,r0,ch,cq.Vector(offset,0,0)),cq.Solid.makeCylinder(b['clearance_d']/2,H-z,cq.Vector(offset,0,z))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    f=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,2,21,1,(1,0,0));t=hlr(s,(0,0,-1),(1,0,0));return f,a,b,t
if __name__=='__main__':make_model(ROOT/'SPURV-0147.step')
