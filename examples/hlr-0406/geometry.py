import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='6f94d06a255696f00706409ab5333965024e3caf584ad9febb50bd4c427f75ec'
def validate_authority(path=ROOT/'requirements.json'):
 b=Path(path).read_bytes()
 if hashlib.sha256(b).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(b)
def wedge(cx,cz,start,sweep,y0,y1):
 def q(t):
  a=math.radians(t);return (cx+16*math.cos(a),cz+16*math.sin(a))
 w=cq.Workplane('XZ').moveTo(cx,cz).lineTo(*q(start)).threePointArc(q(start+sweep/2),q(start+sweep)).lineTo(cx,cz).close()
 return w.extrude(-(y1-y0)).val().translate(V(0,y0,0))
def envelope(m=None):
 R1,R2=(12,10)if m=='wrong_swapped_radii'else (10,12)
 t=1.2 if m=='wrong_gauge'else 1
 h1=2*R1;h2=h1+2*R2;c1=R1;c2=h1+R2
 # One explicit continuous normal-offset wire, no contacting solid assembly.
 w=cq.Workplane('XZ').moveTo(0,-t).lineTo(12,-t)
 def arc(w,cx,cz,r,from_phi,to_phi):
  a=math.radians((from_phi+to_phi)/2);b=math.radians(to_phi)
  if m=='faceted':
   for j in range(1,9):
    u=math.radians(from_phi+(to_phi-from_phi)*j/8);w=w.lineTo(cx+r*math.cos(u),cz+r*math.sin(u))
   return w
  return w.threePointArc((cx+r*math.cos(a),cz+r*math.sin(a)),(cx+r*math.cos(b),cz+r*math.sin(b)))
 w=arc(w,12,c1,R1+t,-90,90).lineTo(-10,h1+t)
 w=arc(w,-10,c2,R2-t,270,90).lineTo(4,h2-t).lineTo(4,h2+t).lineTo(-10,h2+t)
 w=arc(w,-10,c2,R2+t,90,270).lineTo(12,h1-t)
 w=arc(w,12,c1,R1-t,90,-90).lineTo(0,t).close()
 return w.extrude(-(81 if m=='wrong_y'else 80)).val()
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=envelope(m)
 wa=(-40,-10);ya=(20,45);wb=(130,170);yb=(-1,14)
 if m=='A_angle_same_volume':wa=(0,30)
 if m=='A_y_same_volume':ya=(32,57)
 if m=='B_angle_same_volume':wb=(185,225)
 if m=='B_closed_same_volume':yb=(32,46)
 if m=='A_edge_open_same_volume':ya=(-1,25)
 if m=='wrong_A_sector':wa=(-40,-8)
 if m=='wrong_B_depth':yb=(-1,16)
 if m=='A_seam':wa=(-96,-10)
 if m!='missing_A':s=s.cut(wedge(12,12 if m=='wrong_swapped_radii'else 10,wa[0],wa[1]-wa[0],*ya))
 if m!='missing_B':s=s.cut(wedge(-10,34 if m=='wrong_swapped_radii'else 32,wb[0],wb[1]-wb[0],*yb))
 if m=='separated_join':
  s=s.cut(cq.Solid.makeBox(.15,82,3,V(11.925,-1,-1.5)))
 s=s.clean();assert s.isValid();cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(1,0,0)),*[cut_projection(s,1,y,-1,(1,0,0))for y in (10,32,60)]
if __name__=='__main__':make_model(ROOT/'SPURV-0406.step')
