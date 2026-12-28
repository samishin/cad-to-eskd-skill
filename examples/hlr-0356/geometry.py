import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;V=cq.Vector
RAW_SHA='702d5ba25c0ac32013468ab8b67ff77edc6e5ddbe4f10ffd74343723eb7c5993'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def polar(cx,cy,r,a,z):a=math.radians(a);return V(cx+r*math.cos(a),cy+r*math.sin(a),z)
def arc(cx,cy,r,a,b,z):return cq.Edge.makeThreePointArc(polar(cx,cy,r,a,z),polar(cx,cy,r,(a+b)/2,z),polar(cx,cy,r,b,z))
def sector(cx,cy,ri,ro,a,b,z,h):
 p,q=polar(cx,cy,ro,a,z),polar(cx,cy,ro,b,z);r,s=polar(cx,cy,ri,b,z),polar(cx,cy,ri,a,z)
 w=cq.Wire.assembleEdges([arc(cx,cy,ro,a,b,z),cq.Edge.makeLine(q,r),arc(cx,cy,ri,b,a,z),cq.Edge.makeLine(s,p)])
 return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def roundrect(x0,x1,y0,y1,r,z,h):
 cx0,cx1=x0+r,x1-r;cy0,cy1=y0+r,y1-r
 edges=[cq.Edge.makeLine(V(cx0,y0,z),V(cx1,y0,z)),arc(cx1,cy0,r,-90,0,z),cq.Edge.makeLine(V(x1,cy0,z),V(x1,cy1,z)),arc(cx1,cy1,r,0,90,z),cq.Edge.makeLine(V(cx1,y1,z),V(cx0,y1,z)),arc(cx0,cy1,r,90,180,z),cq.Edge.makeLine(V(x0,cy1,z),V(x0,cy0,z)),arc(cx0,cy0,r,180,270,z)]
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],V(0,0,h))
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def make_model(path,mode=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);body=box(0,151 if mode=='longer'else 150,0,104,0,22)
 pockets=[(8,65,8,43,14),(8,65,53,96,10),(89,150,8,43,12),(89,142,53,104,16)]
 for i,(x0,x1,y0,y1,z) in enumerate(pockets):
  if mode=='C1_shift'and i==0:x0-=1;x1-=1
  if mode=='C3_closed'and i==2:x0-=1;x1-=1
  if mode=='C4_closed'and i==3:y0-=1;y1-=1
  if mode=='C2_depth'and i==1:z+=1
  if mode=='rib_missing'and i==0:x1=89
  body=body.cut(box(x0,x1,y0,y1,-1,z))
 if mode=='C4_breakthrough':body=body.cut(box(130,138,85,100,15,23))
 dx=2 if mode=='window_shift'else 0
 body=body.cut(roundrect(70+dx,84+dx,35,59,2 if mode=='wrong_R'else 3,-1,21 if mode=='window_blind'else 24))
 for i,(x0,x1,y0,y1,z)in enumerate([(14,38,16,34,26),(103,127,60,78,26),(22,52,66,88,30)]):
  if i==2 and mode=='P3_shift':x0+=1;x1+=1
  if i==2 and mode=='P3_wrong_height':z=26
  if i==0 and mode=='P1_shift':y0+=1;y1+=1
  body=body.fuse(box(x0,x1,y0,y1,22,z))
 body=body.clean();assert body.isValid()and len(body.Solids())==1,'one solid';cq.exporters.export(body,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,70,1,(-1,0,0)),cut_projection(s,0,110,-1,(0,-1,0)),cut_projection(s,0,77,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0356.step')
