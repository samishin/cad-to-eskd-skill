"""SOURCE-ONLY CAD draft, not run; actual BRep later on isolated FreeCAD slot."""
from pathlib import Path
import math,json

def make_model(path,raw=None):
 import FreeCAD as App,Part
 V=App.Vector
 Q=raw or json.loads(Path(__file__).with_name('requirements.json').read_text());B=Q['plate'];height=B['z_max']-B['z_min']
 s=Part.makeBox(B['x_max']-B['x_min'],B['y_max']-B['y_min'],height,V(B['x_min'],B['y_min'],B['z_min']))
 def add(a,b,k):return tuple(x+k*y for x,y in zip(a,b))
 def line(a,b,z):return Part.makeLine(V(a[0],a[1],z),V(b[0],b[1],z))
 def arc(c,r,a,b,z):
  p=lambda t:V(c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)
  return Part.Arc(p(a),p((a+b)/2),p(b)).toShape()
 for c in Q['closed_contours']:
  a,b=c['left_center_xy'],c['right_center_xy'];r0,r1=c['left_radius'],c['right_radius'];d=b[0]-a[0];assert a[1]==b[1] and d>abs(r1-r0)
  nx=(r0-r1)/d;ny=math.sqrt(1-nx*nx);nu=(nx,ny);nl=(nx,-ny);lu,ld,ru,rd=add(a,nu,r0),add(a,nl,r0),add(b,nu,r1),add(b,nl,r1);lo,hi=c['z_range'];z=lo-.2;al,au=math.atan2(-ny,nx),math.atan2(ny,nx)
  wire=Part.Wire([line(ld,rd,z),arc(b,r1,al,au,z),line(ru,lu,z),arc(a,r0,au,al+2*math.pi,z)]);assert wire.isClosed() and wire.isValid()
  face=Part.Face(wire);body=face.extrude(V(0,0,hi-lo+.4));assert body.isValid();s=s.cut(body)
 n=Q['edge_open_contour'];cx,cy=n['center_xy'];r=n['radius'];assert n['edge']=='y_max' and math.isclose(n['corridor_width'],2*r);lo,hi=n['z_range'];z=lo-.2;ymax=n['mouth_y']+.5
 # True semicircle lower arc from left to right, tangent to two vertical lines.
 wire=Part.Wire([arc((cx,cy),r,math.pi,2*math.pi,z),line((cx+r,cy),(cx+r,ymax),z),line((cx+r,ymax),(cx-r,ymax),z),line((cx-r,ymax),(cx-r,cy),z)]);assert wire.isClosed() and wire.isValid();body=Part.Face(wire).extrude(V(0,0,hi-lo+.4));assert body.isValid();s=s.cut(body).removeSplitter();assert s.isValid() and len(s.Solids)==1 and s.Volume>0;s.exportStep(str(path));return s
