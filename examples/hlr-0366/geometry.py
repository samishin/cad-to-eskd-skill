import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='fc6218816c0e58f2e057cfc18cf20c343572bf03c4b173ecc7f132f1ba31acfa'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(s,v):return tuple(s*x for x in v)
def n(th):return(-math.sin(th),math.cos(th))
def point(x,z):return V(x,0,z)
def segments(m=None):
 # Geometric midcurve only, not a physical neutral layer.
 r=validate_authority()['geometry'];t=r['base']['normal_thickness'];s=[];p=(0.,0.);th=0.
 def line(end):
  nonlocal p
  s.append(('line',p,end,th));p=end
 def arc(delta,R):
  nonlocal p,th
  k=math.copysign(R,delta);c=add(p,mul(k,n(th)));end=add(c,mul(-k,n(th+delta)));s.append(('arc',p,end,th,delta,c,k));p=end;th+=delta
 for b in r['bands']:
  id=b['id'];start=b['start_x']+(1 if m==id+'_shift'else 0)
  line((start,0));side=b['side_z']*(-1 if m in(id+'_mirror','both_mirror')else 1);R=b['inner_radius']+t/2+(1 if m==id+'_radius'else 0);a=math.radians(b['angle_deg']+(5 if m==id+'_angle'else 0))*side;L=b['straight_ramp_length']+(1 if m==id+'_ramp'else 0);W=b['plateau_length']+(2 if m==id+'_plateau'else 0)
  arc(a,R);line(add(p,(L*math.cos(th),L*math.sin(th))));arc(-a,R);line(add(p,(W,0)));arc(-a,R);line(add(p,(L*math.cos(th),L*math.sin(th))));arc(a,R)
 line((190,0));return s
def wire_edges(ss,off,vertical=False,poly=False):
 out=[]
 for item in ss:
  tag,p,q,th=item[:4]
  if tag=='line':
   n0=(0,1)if vertical else n(th);p=add(p,mul(off,n0));q=add(q,mul(off,n0));out.append(cq.Edge.makeLine(point(*p),point(*q)))
  else:
   da,c,k=item[4:];pts=[]
   for a in range(5 if poly else 3):
    th0=th+da*a/(4 if poly else 2);q0=add(c,mul(-k,n(th0)));q0=add(q0,mul(off,(0,1)if vertical else n(th0)));pts.append(point(*q0))
   if poly or vertical:out.extend(cq.Edge.makeLine(a,b)for a,b in zip(pts,pts[1:]))
   else:out.append(cq.Edge.makeThreePointArc(*pts))
 return out
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];ss=segments(m);off=.8 if m=='thickness'else .75
 upper=wire_edges(ss,off,m=='vertical_offset',m=='polygon_arcs');lower=wire_edges(ss,-off,m=='vertical_offset',m=='polygon_arcs')
 a,b=upper[0].startPoint(),upper[-1].endPoint();c,d=lower[0].startPoint(),lower[-1].endPoint();w=cq.Wire.assembleEdges(upper+[cq.Edge.makeLine(b,d)]+lower+[cq.Edge.makeLine(c,a)]);s=cq.Solid.extrudeLinear(w,[],V(0,86,0))
 if m!='E_missing':
  x,y=(89 if m=='E_shift'else 88,44 if m=='E_y'else 42);x=110 if m=='E_move'else x;rx,ry=(math.sqrt(66),math.sqrt(66))if m=='E_circle'else(6,11)if m=='E_rotate'else(11,6)
  e=cq.Wire.makeEllipse(rx,ry,V(x,y,-off),V(0,0,1),V(1,0,0));s=s.cut(cq.Solid.extrudeLinear(e,[],V(0,0,2*off)))
 if m!='N_missing':
  s=s.cut(cq.Solid.makeCylinder(8 if m=='N_radius'else 7,8,V(179 if m=='N_closed'else 190,24 if m=='N_mirror'else 63 if m=='N_shift'else 62,-4)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1,'one actual civil educational body';cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,18,1,(-1,0,0)),cut_projection(s,0,88,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0366.step')
