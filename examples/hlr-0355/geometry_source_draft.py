"""SOURCE-ONLY CAD implementation draft; NOT run. For isolated later FreeCAD/OCC slot.
Authorial civilian polymer cover. Geometry does not establish material/process.
"""
from pathlib import Path
import json,math

def make_model(path,requirements=None):
 import FreeCAD as App, Part
 V=App.Vector
 R=requirements or json.loads(Path(__file__).with_name('requirements-plan.json').read_text());S=R['shell'];k=math.tan(math.radians(S['face_draft_deg']));t=S['wall_normal_thickness']*math.sqrt(1+k*k);z0=S['floor_thickness'];z1=S['z_open']
 def half(a,z,inner=False):return S['bottom_half_'+a]+k*z-(t if inner else 0)
 def face(points):return Part.Face(Part.makePolygon([V(*p) for p in points+[points[0]]]))
 def planar_frustum(a,b,inner=False):
  def section(z):
   x,y=half('x',z,inner),half('y',z,inner)
   return [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
  low=section(a);high=section(b)
  fs=[face(list(reversed(low))),face(high)]
  for i in range(4):j=(i+1)%4;fs.append(face([low[i],low[j],high[j],high[i]]))
  s=Part.makeSolid(Part.makeShell(fs));assert s.isValid() and len(s.Solids)==1 and s.Volume>0,'analytic planar frustum';return s
 outer=planar_frustum(0,z1);inner=planar_frustum(z0,z1+.5,True);body=outer.cut(inner)
 for r in R['ribs']:
  sign=-1 if r['wall'][1]=='-' else 1;ax=r['wall'][0];top=r['wall_top_z'];offset=r['fixed_other_axis_center']-r['thickness']/2
  # Drafted wall-to-rib join uses same analytic inner plane and common face.
  points=[(sign*half(ax,z0,True),z0),(r['floor_tip'],z0),(sign*half(ax,top,True),top)]
  if ax=='x':q=face([(x,offset,z) for x,z in points]).extrude(V(0,r['thickness'],0))
  else:q=face([(offset,y,z) for y,z in points]).extrude(V(r['thickness'],0,0))
  assert q.isValid() and q.Volume>0;body=body.fuse(q)
 for b in R['bosses']:
  x,y=b['center_xy'];lo=b['base_z'];hi=b['top_z'];p=Part.makeCone(b['base_radius'],b['top_radius'],hi-lo,V(x,y,lo));body=body.fuse(p)
  bore=Part.makeCylinder(b['blind_bore_radius'],hi-b['blind_bore_floor_z']+.5,V(x,y,b['blind_bore_floor_z']));body=body.cut(bore)
 body=body.removeSplitter();assert body.isValid() and len(body.Solids)==1 and body.Volume>0,'must be actual connected single solid';body.exportStep(str(path));return body
