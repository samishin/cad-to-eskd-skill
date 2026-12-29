import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='fc11587cd965f1a99d0b17fd5fdd165633eadef816247ab507aac4d795ba0649'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cyl(38,0,8).fuse(cyl(32,8,40)).clean()
 A=(-6,0);B=(7,0)
 if m=='mirror_A_B_centers_x':A=(6,0);B=(-7,0)
 if m=='shift_A_B_y_together':A=(-6,3);B=(7,3)
 if m=='rotate_A_B_90':A=(0,-6);B=(0,7)
 if m=='A_B_different_separation':B=(8,0)
 if m=='no_actual_overlap':B=(14,0)
 za,zb=((12,40),(0,26))if m=='reverse_A_B_openings'else((0,28),(14,40))
 if m=='A_depth_wrong':za=(0,29)
 if m=='B_depth_wrong':zb=(13,40)
 if m=='A_full_through':za=(0,40)
 if m=='B_full_through':zb=(0,40)
 ra,rb=(8,9)if m=='swap_A_B_radii_without_depth'else(9,8)
 if m!='missing_A':s=s.cut(cyl(ra,*za,*A)).clean()
 if m!='missing_B':s=s.cut(cyl(rb,*zb,*B)).clean()
 if m!='remove_H':s=s.cut(cyl(3,0,5 if m=='H_wrong_floor'else 20 if m=='H_communicates_wrong'else 4,3 if m=='H_communicates_wrong'else 16,0 if m=='H_communicates_wrong'else 15 if m=='mirror_H_y'else -15)).clean()
 assert s.isValid()and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,-15,-1,(1,0,0)),cut_projection(s,2,10,1,(1,0,0)),cut_projection(s,2,20,1,(1,0,0)),cut_projection(s,2,34,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0403.step')
