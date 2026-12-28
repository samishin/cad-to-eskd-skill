"""Actual civil educational model: genuine frustum, eccentric blind hole, independent finite flat."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
def model(path,mut=''):
 head=cq.Solid.makeCylinder(18+(.5 if mut=='head_diameter' else 0),12+(mut=='head_length'))
 cone=cq.Solid.makeCone(14+(.5 if mut=='cone_large' else 0),9+(.5 if mut=='cone_small' else 0),40+(mut=='cone_length'),V(0,0,12))
 if mut=='cylinder_instead_cone':cone=cq.Solid.makeCylinder(math.sqrt((196+126+81)/3),40,V(0,0,12))
 if mut=='reverse_cone':cone=cq.Solid.makeCone(9,14,40,V(0,0,12))
 grip=cq.Solid.makeCylinder(9+(.5 if mut=='grip_diameter' else 0),24+(mut=='overall'),V(0,0,52))
 s=head.fuse(cone).fuse(grip).clean()
 if mut!='no_flat':
  x=-20;y=-22;z=2+(mut=='flat_shift');h=8+(mut=='flat_length');dy=8+(mut=='flat_offset')
  if mut=='flat_on_cone':z=16;dy=11
  if mut=='flat_opposite':y=14
  if mut=='flat_full_head':z=0;h=12
  s=s.cut(cq.Solid.makeBox(40,dy,h,V(x,y,z)))
 if mut!='no_hole':
  x=2+(mut=='hole_x');y=0+(mut=='hole_y');r=3.5+(.5 if mut=='hole_diameter' else 0);z=60-(mut=='hole_depth')
  if mut=='hole_centered':x=0
  if mut=='hole_mirror':x=-2
  if mut=='hole_through':z=0
  s=s.cut(cq.Solid.makeCylinder(r,77-z,V(x,y,z)))
  if mut=='hole_cone':s=s.cut(cq.Solid.makeCone(0,r,2,V(x,y,z-2)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1;return ss[0].Solids()[0]
def views(s):
 return {'F':hlr(s,(0,-1,0),(1,0,0)), 'T':hlr(s,(0,0,1),(1,0,0)), 'A':cut_projection(s,1,0,-1,(1,0,0)), 'B':cut_projection(s,0,0,1,(0,1,0))}
if __name__=='__main__':model(ROOT/'SPURV-0339.step')
