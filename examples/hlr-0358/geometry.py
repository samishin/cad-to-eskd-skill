import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;V=cq.Vector
RAW_SHA='81f8601f420877da1dd9cfabd57fb6fa6a26cba076774b5b8750b960ebcaa10c'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def sector(cx,cy,r,w,z0,z1,start=0,sweep=90):
 p=[V(r-w/2,0,z0),V(r+w/2,0,z0),V(r+w/2,0,z1),V(r-w/2,0,z1)]
 wire=cq.Wire.makePolygon(p,close=True);return cq.Solid.revolve(wire,[],sweep,V(0,0,0),V(0,0,1)).rotate(V(0,0,0),V(0,0,1),start).translate(V(cx,cy,0))
def round_sector(cx,cy,r,rr,z,start=180,sweep=90):
 a,b,c,d=V(r-rr,0,z),V(r+rr,0,z),V(r+rr,0,27),V(r-rr,0,27)
 wire=cq.Wire.assembleEdges([cq.Edge.makeThreePointArc(a,V(r,0,z-rr),b),cq.Edge.makeLine(b,c),cq.Edge.makeLine(c,d),cq.Edge.makeLine(d,a)])
 return cq.Solid.revolve(wire,[],sweep,V(0,0,0),V(0,0,1)).rotate(V(0,0,0),V(0,0,1),start).translate(V(cx,cy,0))
def tongue(x=54,tip=12,root=20,ext=16):
 p=[V(x,-ext,6),V(x,0,6),V(x,0,root),V(x,-ext,tip)]
 return cq.Solid.extrudeLinear(cq.Wire.makePolygon(p,close=True),[],V(16,0,0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);body=box(0,127 if m=='body_length'else 126,0,88,0,26)
 if m!='A_missing':body=body.cut(sector(0,0,27 if m=='A_R'else 26,9 if m=='A_width'else 8,15 if m=='A_depth'else 16,27,5 if m=='A_closed'else 0,85 if m=='A_closed'else 90))
 if m=='B_rect':body=body.cut(sector(126,88,32,10,13,27,180))
 elif m!='B_missing':body=body.cut(round_sector(126,88,33 if m=='B_R'else 32,4 if m=='B_bottom_R'else 5,17 if m=='B_depth'else 18,180,85 if m=='B_closed'else 90))
 body=body.fuse(tongue(55 if m=='tongue_shift'else 54,20 if m=='tongue_mirror'else 12,12 if m=='tongue_mirror'else 20,17 if m=='extension'else 16));dx=1 if m=='pad_shift'else 0
 body=body.fuse(box(47+dx,82+dx,30,54,-5 if m=='pad_height'else -4,0)).clean();assert body.isValid()and len(body.Solids())==1,'one solid';cq.exporters.export(body,str(path),exportType='STEP')
def radial(s,cx,cy,az):
 p=s.translate(V(-cx,-cy,0)).rotate(V(0,0,0),V(0,0,1),-az)
 return cut_projection(p,1,0,1,(-1,0,0))
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),radial(s,0,0,45),radial(s,126,88,225),cut_projection(s,0,62,-1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0358.step')
