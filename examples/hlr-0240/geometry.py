"""Civilian annular flange with three separate sector lands of different heights."""
from pathlib import Path
import math,sys,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview23-exact/scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sector(ri,ro,a,b,z,h):
    def p(r,t):t=math.radians(t);return (r*math.cos(t),r*math.sin(t))
    return cq.Workplane('XY',origin=(0,0,z)).moveTo(*p(ri,a)).lineTo(*p(ro,a)).threePointArc(p(ro,(a+b)/2),p(ro,b)).lineTo(*p(ri,b)).threePointArc(p(ri,(a+b)/2),p(ri,a)).close().extrude(h).val()
def model(path,mut=None):
    OD=60+.5*(mut=='OD');ID=20+.5*(mut=='ID');t=12+(mut=='base_t')
    s=cq.Solid.makeCylinder(OD,t).cut(cq.Solid.makeCylinder(ID,t+2,V(0,0,-1)))
    for i,(ri,ro,a,b,h) in enumerate(((26,49,-25,30,8),(30,55,65,118,14),(24,46,192,246,20)),1):
        if mut==f'missing_P{i}':continue
        s=s.fuse(sector(ri+.5*(mut==f'ri{i}'),ro+.5*(mut==f'ro{i}'),a+2*(mut==f'a{i}'),b+2*(mut==f'b{i}'),t,h+(mut==f'h{i}')))
    for i,(r,ang,d,depth,h) in enumerate(((37,0,6,9,8),(43,90,8,11,14)),1):
        if mut==f'missing_O{i}':continue
        r+=.5*(mut==f'r{i}');ang+=2*(mut==f'angle{i}');d+=1*(mut==f'd{i}');dep=depth+(mut==f'depth{i}')
        z=t+h+(mut==f'h{i}');a=math.radians(ang);p=V(r*math.cos(a),r*math.sin(a),z-dep)
        s=s.cut(cq.Solid.makeCylinder(d/2,dep+2,p))
    if mut=='extra_O3':s=s.cut(cq.Solid.makeCylinder(3,5,V(-25,-25,29)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def radial_cut(s,angle):
    v=s.rotate(V(0,0,0),V(0,0,1),-angle)
    return cut_projection(v,1,0,-1,(1,0,0))
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),radial_cut(s,0),radial_cut(s,90),radial_cut(s,225)
if __name__=='__main__':model(ROOT/'SPURV-0240.step')
