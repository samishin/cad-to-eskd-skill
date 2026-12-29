import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='52f8b97faa4c84ac613bea03a472339804f4fd9828c63d350e6edab78619ae3b'
def validate_authority(path=ROOT/'requirements.json'):
 b=Path(path).read_bytes()
 if hashlib.sha256(b).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(b)
def cyl(r,z,h,x=0,y=0):return cq.Solid.makeCylinder(r,h,V(x,y,z),V(0,0,1))
def slab(axis,lo,width,slope):
 if axis=='X':
  w=cq.Workplane('XZ').moveTo(-24,lo-24*slope).lineTo(24,lo+24*slope).lineTo(24,lo+width+24*slope).lineTo(-24,lo+width-24*slope).close()
  return w.extrude(50).val().translate(V(0,25,0))
 w=cq.Workplane('YZ').moveTo(-24,lo-24*slope).lineTo(24,lo+24*slope).lineTo(24,lo+width+24*slope).lineTo(-24,lo+width-24*slope).close()
 return w.extrude(50).val().translate(V(-25,0,0))
def envelope():
 return cyl(14,0,10).fuse(cyl(20,10,40)).fuse(cyl(14,50,10)).clean()
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=envelope()
 a,b,da,db=23,36,16,17
 xa,xb=.15,-.12;aa,ab=3,3;axisA,axisB='X','Y'
 hx=8;hy=0;hr=2.5;h=5
 if m=='A_mirror_same_volume':xa=-xa
 if m=='B_mirror_same_volume':xb=-xb
 if m=='A_shift_same_volume':a=24.5
 if m=='B_rotate_same_volume':axisB='X'
 if m=='H_mirror_same_volume':hx=-8
 if m=='depth_swap_same_volume':da,db=db,da
 if m=='A_flat_same_volume':xa=0
 if m=='B_flat_same_volume':xb=0
 if m=='wrong_A_width':aa=2.8
 if m=='wrong_B_width':ab=3.2
 if m=='wrong_A_radius':da=15.5
 if m=='wrong_H_depth':h=6
 if m=='H_through':h=60
 if m=='B_near_shoulder':b=49
 def groove(axis,l,width,slope,r):
  ring=cyl(24,-1,62).cut(cyl(r,-2,64));return ring.intersect(slab(axis,l,width,slope))
 if m!='missing_A':s=s.cut(groove(axisA,a,aa,xa,da))
 if m!='missing_B':s=s.cut(groove(axisB,b,ab,xb,db))
 if m!='missing_H':s=s.cut(cyl(hr,-1,h+1,hx,hy))
 s=s.clean();assert s.isValid();cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),cut_projection(s,2,24.5,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0407.step')
