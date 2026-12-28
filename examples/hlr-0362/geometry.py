import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;V=cq.Vector
RAW_SHA='e4a729ec37fc396dc957834a07b04cd222f7194627777897d0456df511136605'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def polar(cx,cy,r,a,z):a=math.radians(a);return V(cx+r*math.cos(a),cy+r*math.sin(a),z)
def arc(cx,cy,r,a,b,z):return cq.Edge.makeThreePointArc(polar(cx,cy,r,a,z),polar(cx,cy,r,(a+b)/2,z),polar(cx,cy,r,b,z))
def sector(cx,cy,ri,ro,a,b,z,h):
 p,q=polar(cx,cy,ro,a,z),polar(cx,cy,ro,b,z);r,s=polar(cx,cy,ri,b,z),polar(cx,cy,ri,a,z);w=cq.Wire.assembleEdges([arc(cx,cy,ro,a,b,z),cq.Edge.makeLine(q,r),arc(cx,cy,ri,b,a,z),cq.Edge.makeLine(s,p)])
 return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);body=cq.Solid.makeCylinder(41 if m=='root_R'else 42,24);n=9 if m=='nine_lobes'else 10;phase=18 if m=='lobe_phase'else 0
 for k in range(n):
  p=polar(0,0,42,k*360/n+phase,0);body=body.fuse(cq.Solid.makeCylinder(7 if m=='lobe_R'else 8,24,p))
 if m!='bore_missing':body=body.cut(cq.Solid.makeCylinder(8,26,V(0,0,-1)))
 if m!='P_missing':
  p=V(16 if m=='P_shift'else 15,-9 if m=='P_reflect'else 9,-1 if m=='P_through'else 18 if m=='P_depth'else 19);body=body.cut(cq.Solid.makeCylinder(8,26 if m=='P_through'else 8,p))
 if m!='Q_missing':
  a,b=(155,210)if m=='Q_phase'else(150,205);b=210 if m=='Q_sweep'else b
  body=body.cut(sector(0,0,23 if m=='Q_inner'else 24,33 if m=='Q_outer'else 32,a,b,-1,25 if m=='Q_through'else 9 if m=='Q_depth'else 8))
 body=body.clean();assert body.isValid()and len(body.Solids())==1,'one simple educational body';cq.exporters.export(body,str(path),exportType='STEP')
def views(s):
 r=s.rotate(V(0,0,0),V(0,0,1),-177.5);return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,9,1,(-1,0,0)),cut_projection(r,1,0,1,(-1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0362.step')
