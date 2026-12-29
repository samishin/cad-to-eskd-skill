"""Nonfunctional civilian integral three-web flange exhibit."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
WEBS=[(-25,25),(95,150),(215,285)]
def annulus(r,z,h,ri=14):return cq.Solid.makeCylinder(r,h,V(0,0,z)).cut(cq.Solid.makeCylinder(ri,h,V(0,0,z))).clean()
def sector(a,b,z0,z1,r=22,ri=14):
 p=[(0,0)]+[(100*math.cos(math.radians(t)),100*math.sin(math.radians(t))) for t in (a,b)]
 w=cq.Workplane('XY').workplane(offset=z0).polyline(p).close().extrude(z1-z0).val()
 return annulus(r,z0,z1-z0,ri).intersect(w).clean()
def blank(mut=''):
 z0=7 if mut=='step_shift' else 6;z1=20
 s=annulus(34,0,z0).fuse(annulus(30,z1,26-z1))
 webs=WEBS
 if mut=='web_rotate':webs=[(a+10,b+10) for a,b in WEBS]
 if mut=='web_swap':webs=[(-27.5,27.5),(97.5,147.5),(215,285)]
 if mut=='web_mirror':webs=[(-b,-a) for a,b in WEBS]
 if mut=='web_merge':webs=[(-25,80),(215,285)] # same total width 175°, two components
 if mut=='no_web':webs=WEBS[:2]
 if mut=='continuous':s=s.fuse(annulus(22,z0,z1-z0))
 else:
  for a,b in webs:s=s.fuse(sector(a,b,z0,z1,23 if mut=='web_outer' else 22))
 return s.clean()
def make_model(path,mut=''):
 s=blank(mut)
 if mut!='no_lower1':s=s.cut(cq.Solid.makeCylinder(2.5 if mut=='lower_swap' else 3,7 if mut=='step_shift' else 6,V(-27,0,0)))
 if mut!='no_lower2':s=s.cut(cq.Solid.makeCylinder(3 if mut=='lower_swap' else 2.5,7 if mut=='step_shift' else 6,V(0,25,0)))
 if mut!='no_upper1':s=s.cut(cq.Solid.makeCylinder(2,4 if mut=='upper_blind' else 6,V(-25 if mut=='upper_mirror' else 20 if mut=='upper_shift' else 25,0,20)))
 if mut!='no_upper2':s=s.cut(cq.Solid.makeCylinder(2.5,6,V(0,-25,20)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def radial(s,a):
 q=s.rotate((0,0,0),(0,0,1),-a)
 g=cut_projection(q,1,0,-1,(1,0,0));g['source_azimuth_deg']=a
 return g
def views(s):
 return dict(T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),F=hlr(s,(0,-1,0),(1,0,0)),F2=hlr(s,(1,0,0),(0,1,0)),A=radial(s,0),B=radial(s,60),V=radial(s,120),C=radial(s,90),G=cut_projection(s,2,13,1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0404.step')
