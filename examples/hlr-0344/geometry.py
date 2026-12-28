"""Civil educational analytical template; true circular walls and tangent segments."""
from pathlib import Path
import math,json,hashlib,copy
import cadquery as cq
from section_geometry import hlr,cut_projection
from mutations import variants
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def model(path,m=None):
 Q=next((x['requirements'] for x in variants() if x['id']==m),R);p=Q['plate'];height=p['z_max']-p['z_min'];s=cq.Solid.makeBox(p['x_max']-p['x_min'],p['y_max']-p['y_min'],height,V(p['x_min'],p['y_min'],p['z_min']))
 def line(a,b,z):return cq.Edge.makeLine(V(a[0],a[1],z),V(b[0],b[1],z))
 def arc(c,r,a,b,z):
  p=lambda t:V(c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)
  return cq.Edge.makeThreePointArc(p(a),p((a+b)/2),p(b))
 for c in Q['closed_contours']:
  a,b=c['left_center_xy'],c['right_center_xy'];r0,r1=c['left_radius'],c['right_radius'];d=b[0]-a[0];assert a[1]==b[1] and d>abs(r1-r0)
  nx=(r0-r1)/d;ny=math.sqrt(1-nx*nx);nu=(nx,ny);nl=(nx,-ny);lu,ld,ru,rd=add(a,nu,r0),add(a,nl,r0),add(b,nu,r1),add(b,nl,r1);lo,hi=c['z_range'];z=lo-.2;al,au=math.atan2(-ny,nx),math.atan2(ny,nx)
  wire=cq.Wire.assembleEdges([line(ld,rd,z),arc(b,r1,al,au,z),line(ru,lu,z),arc(a,r0,au,al+2*math.pi,z)]);assert wire.IsClosed() and wire.isValid();body=cq.Solid.extrudeLinear(wire,[],V(0,0,hi-lo+.4));assert body.isValid();s=s.cut(body)
 n=Q['edge_open_contour'];cx,cy=n['center_xy'];r=n['radius'];assert n['edge']=='y_max' and math.isclose(n['corridor_width'],2*r);lo,hi=n['z_range'];z=lo-.2;ymax=n['mouth_y']+.5
 wire=cq.Wire.assembleEdges([arc((cx,cy),r,math.pi,2*math.pi,z),line((cx+r,cy),(cx+r,ymax),z),line((cx+r,ymax),(cx-r,ymax),z),line((cx-r,ymax),(cx-r,cy),z)]);assert wire.IsClosed() and wire.isValid();body=cq.Solid.extrudeLinear(wire,[],V(0,0,hi-lo+.4));assert body.isValid();s=s.cut(body).clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,70,1,(0,1,0)),cut_projection(s,0,104,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0344.step')
