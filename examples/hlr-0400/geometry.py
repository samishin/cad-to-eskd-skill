"""Nonfunctional civilian ring/shim exhibition geometry."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def blank():return cq.Solid.makeCylinder(28,8).cut(cq.Solid.makeCylinder(14,8)).clean()
def sector(a,b,z0,z1,rmin=0):
 # Outer triangle spans beyond nominal ring; radial faces remain exact PLANEs.
 p=[(0,0)]+[(80*math.cos(math.radians(t)),80*math.sin(math.radians(t))) for t in (a,b)]
 s=cq.Workplane('XY').workplane(offset=z0).polyline(p).close().extrude(z1-z0).val()
 if rmin:s=s.cut(cq.Solid.makeCylinder(rmin,z1-z0,V(0,0,z0)))
 return s
def make_model(path,mut=''):
 s=blank()
 lo=(-10,12) if mut=='lower_mirror' else (7,29) if mut=='both_shift' else (2,24) if mut=='swapped' else (-12,10)
 if mut=='both_shift':lo=(-7,15)
 hi=(15,37) if mut=='upper_disjoint' else (-12,10) if mut in ('upper_aligned','swapped') else (7,29) if mut=='both_shift' else (2,24)
 z=4 if mut=='step_shift' else 3
 if mut!='no_lower_gap':s=s.cut(sector(*lo,0,z,18 if mut=='lower_not_radial' else 0))
 if mut!='no_upper_gap':s=s.cut(sector(*hi,z,8,18 if mut=='upper_not_radial' else 0))
 if mut!='no_through':s=s.cut(cq.Solid.makeCylinder(2.5,8,V(0 if mut=='through_shift' else -20,20 if mut=='through_shift' else 0,0)))
 if mut!='no_blind':s=s.cut(cq.Solid.makeCylinder(3,8 if mut=='blind_through' else 2 if mut=='blind_shallow' else 3,V(0,20 if mut=='blind_mirror' else -20,0 if mut=='blind_through' else 6 if mut=='blind_shallow' else 5)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def radial(s,a):
 # Active rotation into exact local section frame; X local radial toward angle.
 q=s.rotate((0,0,0),(0,0,1),-a)
 g=cut_projection(q,1,0,-1,(1,0,0));g['source_azimuth_deg']=a
 return g
def views(s):
 return dict(T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),F=hlr(s,(0,-1,0),(1,0,0)),F2=hlr(s,(1,0,0),(0,1,0)),A=radial(s,6),B=radial(s,-5),V=radial(s,18),G=cut_projection(s,2,1.5,1,(1,0,0)),C=cut_projection(s,2,6,1,(1,0,0)),E=cut_projection(s,0,0,1,(0,1,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0400.step')
