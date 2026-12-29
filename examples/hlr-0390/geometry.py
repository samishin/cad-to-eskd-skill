"""Original civilian nonfunctional monolith: opposite noncoaxial true conical bosses, independent blind and through voids."""
import cadquery as cq,json
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def block():return cq.Solid.makeBox(80,60,8)
def make_model(path,mut=''):
 s=block()
 if mut!='no_T':
  a,b=(7,12) if mut=='T_reverse' else (12,7)
  if mut=='T_radius':b=8
  s=s.fuse(cq.Solid.makeCone(a,b,15 if mut=='T_height' else 16,V(21 if mut=='T_shift' else 20,20,8)))
 if mut!='no_B':
  a,b=(10,6) if mut=='B_reverse' else (6,10)
  if mut=='B_radius':b=9
  s=s.fuse(cq.Solid.makeCone(a,b,12,V(64 if mut=='B_shift' else 65,40,-12)))
 if mut!='no_A':
  z=17 if mut=='A_depth' else 0 if mut=='A_through' else 18
  s=s.cut(cq.Solid.makeCylinder(3,24-z,V(21 if mut=='A_shift' else 20,20,z)))
 if mut!='no_C':
  h=6 if mut=='C_depth' else 20 if mut=='C_through' else 5
  s=s.cut(cq.Solid.makeCylinder(2,h,V(66 if mut=='C_shift' else 67,40,-12)))
 if mut!='no_H':
  s=s.cut(cq.Solid.makeCylinder(4,8,V(41 if mut=='H_shift' else 40,40,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 g=dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,1,20,-1,(1,0,0)),B=cut_projection(s,1,40,-1,(1,0,0)),V=cut_projection(s,0,65,1,(0,1,0)))
 # x65 is tangent to eccentric C (x67,R2), never its axial/interior section.
 # OCC section/HLR produces a zero-area coplanar splitting edge: it is not a
 # material boundary or a visible cavity in the retained x<=65 solid.
 def tangent(row):return len(row)==2 and all(abs(x-40)<1e-6 for x,z in row) and sorted(round(z,6) for x,z in row)==[-12,-7]
 assert s.isInside(V(64.9,40,-10),1e-7) and not s.isInside(V(65.1,40,-10),1e-7)
 for key in ('section',):
  old=g['V'][key];assert sum(tangent(row) for row in old)==1;g['V'][key]=[row for row in old if not tangent(row)]
 old=g['V']['full']['sharp'];assert sum(tangent(row) for row in old)==1;g['V']['full']['sharp']=[row for row in old if not tangent(row)]
 return g
if __name__=='__main__':make_model(ROOT/'SPURV-0390.step')
