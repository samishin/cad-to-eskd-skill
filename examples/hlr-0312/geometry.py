from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 h=64+.5*(mut=='height');r=30+.5*(mut=='outer_d');b=10+.5*(mut=='bore');lo=8+.5*(mut=='lower_R');up=5+.5*(mut=='upper_R')
 w=cq.Workplane('XZ').moveTo(b,0).lineTo(r-lo,0)
 if mut=='lower_chamfer':w=w.lineTo(r,lo)
 else:w=w.threePointArc((r-lo+lo/math.sqrt(2),lo-lo/math.sqrt(2)),(r,lo))
 w=w.lineTo(r,h-up)
 if mut=='upper_chamfer':w=w.lineTo(r-up,h)
 else:w=w.threePointArc((r-up+up/math.sqrt(2),h-up+up/math.sqrt(2)),(r-up,h))
 s=w.lineTo(b,h).close().revolve(360,(0,0),(0,1)).val().clean()
 if mut!='no_lower_flat':
  x=26+.5*(mut=='lower_flat_offset');z=6.5+.5*(mut=='lower_flat_end')
  if mut=='lower_mirror':q=cq.Solid.makeBox(20,80,z+1,V(-x-20,-40,-1))
  elif mut=='lower_swap_direction':q=cq.Solid.makeBox(80,20,z+1,V(-40,-x-20,-1))
  else:q=cq.Solid.makeBox(20,80,z+1,V(x,-40,-1))
  s=s.cut(q).clean()
 if mut!='no_upper_flat':
  y=-27-.5*(mut=='upper_flat_offset');z=60.5+.5*(mut=='upper_flat_start')
  if mut=='upper_mirror':q=cq.Solid.makeBox(80,20,h-z+1,V(-40,-y,z))
  elif mut=='upper_swap_direction':q=cq.Solid.makeBox(20,80,h-z+1,V(-y,-40,z))
  else:q=cq.Solid.makeBox(80,20,h-z+1,V(-40,y-20,z))
  s=s.cut(q).clean()
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0312.step')
