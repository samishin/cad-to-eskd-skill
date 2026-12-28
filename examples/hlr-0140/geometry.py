"""Civil educational guide block with stepped skew rounded-rectangle passage."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def rounded(w,h,r,x,y,z,vector):
    a=w/2;b=h/2;k=r/math.sqrt(2);u=a-r;v=b-r
    q=cq.Workplane('XY',origin=(x,y,z)).moveTo(-u,-b).lineTo(u,-b).threePointArc((u+k,-v-k),(a,-v)).lineTo(a,v).threePointArc((u+k,v+k),(u,b)).lineTo(-u,b).threePointArc((-u-k,v+k),(-a,v)).lineTo(-a,-v).threePointArc((-u-k,-v-k),(-u,-b)).close().wire().val()
    return cq.Solid.extrudeLinear(q,[],cq.Vector(*vector))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,c,m,p=[r[k] for k in ('body','channel','mount','boss')]
    changes={'body_width':(b,'x',.5),'body_length':(b,'y',.5),'body_thickness':(b,'z',.5),'lower_width':(c,'lower_width',.5),'lower_height':(c,'lower_height',.5),'lower_r':(c,'lower_r',.5),'shift':(c,'shift_x',.5),'transition':(c,'transition_z',.5),'upper_width':(c,'upper_width',.5),'upper_height':(c,'upper_height',.5),'upper_r':(c,'upper_r',.5),'mount_width':(m,'width',.5),'mount_depth':(m,'depth',.5),'mount_length':(m,'length',.5),'mount_r':(m,'r',.5),'hole_d':(m,'hole_d',.5),'cb_d':(m,'cb_d',.5),'cb_depth':(m,'cb_depth',.5),'boss_d':(p,'diameter',.5),'boss_h':(p,'height',.5),'boss_x':(p,'x',.5)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    H=b['z'];z=c['transition_z'];dx=c['shift_x'];s=cq.Solid.makeBox(b['x'],b['y'],H,cq.Vector(-b['x']/2,-b['y']/2,0))
    s=s.fuse(cq.Solid.makeCylinder(p['diameter']/2,p['height'],cq.Vector(p['x'],p['y'],H)))
    s=s.cut(rounded(c['lower_width'],c['lower_height'],c['lower_r'],0,0,0,(dx,0,z)),rounded(c['upper_width'],c['upper_height'],c['upper_r'],dx,0,z,(0,0,H-z+1)))
    d=H-m['depth'];s=s.cut(rounded(m['width'],m['length'],m['r'],m['x'],0,d,(0,0,m['depth']+1)))
    for i,y in enumerate(m['holes_y']):
        if mutation=='hole_shift' and i==1:y+=.5
        s=s.cut(cq.Solid.makeCylinder(m['hole_d']/2,d,cq.Vector(m['x'],y,0)),cq.Solid.makeCylinder(m['cb_d']/2,m['cb_depth'],cq.Vector(m['x'],y,d-m['cb_depth'])))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    f=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,0,-27,1,(0,1,0));t=hlr(s,(0,0,-1),(1,0,0));return f,a,b,t
if __name__=='__main__':make_model(ROOT/'SPURV-0140.step')
