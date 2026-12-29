import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='c9fa1e5ffc8b6a5f0f96a455ebe69ec2a26c31b3d224422043372e2988e4c1ae'
def validate_authority(path=ROOT/'requirements.json'):
 b=Path(path).read_bytes()
 if hashlib.sha256(b).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(b)
def sect(r,z,h,start,sweep):
 return cq.Solid.makeCylinder(r,h,V(0,0,z),V(0,0,1),sweep).rotate(V(0,0,0),V(0,0,1),start)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 ri=7 if m!='wrong_minor_inner'else 6.7;ro=9 if m!='wrong_minor_outer'else 9.3
 # Entire solid is one exact revolved planar closed meridian.
 w=cq.Workplane('XZ').moveTo(25,-1).lineTo(40,8-ro).threePointArc((40+ro/math.sqrt(2),8-ro/math.sqrt(2)),(40+ro,8)).lineTo(40+ro,30 if m!='wrong_height'else 31).lineTo(40+ri,30 if m!='wrong_height'else 31).lineTo(40+ri,8).threePointArc((40+ri/math.sqrt(2),8-ri/math.sqrt(2)),(40,8-ri)).lineTo(25,1).close()
 s=w.revolve(110 if m!='wrong_sector_angle'else 111,(0,0),(0,1)).val()
 a=37 if m=='shift_closed_window_angle_same_volume'else 25
 b=53 if m=='shift_inner_notch_angle_same_volume'else 65
 if m=='mirror_both_angular_positions_same_volume':a,b=73,34
 if m!='missing_window':s=s.cut(sect(60,0 if m=='window_to_flat'else 3,16 if m=='window_to_flat'else 27 if m=='window_open_end'else 13,a,12 if m!='wrong_window_angle'else 14))
 if m!='missing_notch':s=s.cut(sect(31 if m!='wrong_notch_radius'else 32,-2,4,b,11))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def radial_cut(s,theta):
 a=s.rotate(V(0,0,0),V(0,0,1),-theta)
 return cut_projection(a,1,0,-1,(1,0,0))
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),radial_cut(s,15),radial_cut(s,31),radial_cut(s,70),cut_projection(s,2,5,1,(1,0,0)),cut_projection(s,2,12,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0399.step')
