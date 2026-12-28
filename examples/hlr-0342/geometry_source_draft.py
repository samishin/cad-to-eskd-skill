"""SOURCE-ONLY CAD draft. No BRep generated; run later on isolated FreeCAD slot."""
from pathlib import Path
import json

def make_model(path,raw=None):
 import FreeCAD as App, Part
 V=App.Vector
 Q=raw or json.loads(Path(__file__).with_name('requirements.json').read_text());B=Q['base'];W=Q['windows'];M=Q['mounting_holes'];R=Q['ribs'];z0,z1=B['z_min'],B['z_max'];h=z1-z0
 s=Part.makeBox(B['x_max']-B['x_min'],B['y_max']-B['y_min'],h,V(B['x_min'],B['y_min'],z0))
 a=W['round'];x,y=a['center_xy'];lo,hi=a['z_range'];s=s.cut(Part.makeCylinder(a['diameter']/2,hi-lo+.4,V(x,y,lo-.2)))
 a=W['rectangle'];lo,hi=a['z_range'];s=s.cut(Part.makeBox(a['x_max']-a['x_min'],a['y_max']-a['y_min'],hi-lo+.4,V(a['x_min'],a['y_min'],lo-.2)))
 lo,hi=M['z_range']
 for x,y in M['centers_xy']:s=s.cut(Part.makeCylinder(M['diameter']/2,hi-lo+.4,V(x,y,lo-.2)))
 for r in R:
  x0,x1,y,z=r['x_min'],r['x_max'],r['center_y'],r['z_min'];a,b=r['width_at_min']/2,r['width_at_max']/2
  p=[V(x0,y-a,z),V(x1,y-b,z),V(x1,y+b,z),V(x0,y+a,z)];rib=Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(0,0,r['z_max']-z))
  # Correct single-solid fused integral rib, not separate touching assembly.
  assert rib.isValid() and rib.Volume>0;s=s.fuse(rib)
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1 and s.Volume>0,'connected solid required';s.exportStep(str(path));return s
