import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='3d68e73dba3e35c7958ef03773af1d8f07a1310ed33faa6024219a478752e538'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=cq.Solid.makeBox(101 if m=='length'else 100,70,30)
 if m!='A_missing':
  x=65 if m=='A_reverse'else 0;y=24 if m=='A_shift'else 20;z=29 if m=='A_z'else 30;h=100 if m=='A_through'else 36 if m=='A_len'else 35
  s=s.cut(cq.Solid.makeCylinder(9 if m=='A_r'else 8,h,V(x,y,z),V(1,0,0)))
 if m!='B_missing':
  y=0 if m=='B_reverse'else 45;x=70 if m=='B_shift'else 75;z=29 if m=='B_z'else 30;h=70 if m=='B_through'else 25
  if m=='B_len':y=44;h=26
  s=s.cut(cq.Solid.makeCylinder(11 if m=='B_r'else 10,h,V(x,0 if m=='B_through'else y,z),V(0,1,0)))
 if m!='C_missing':
  x=0 if m=='C_through'else 89 if m=='C_depth'else 90;y=19 if m=='C_shift'else 15
  s=s.cut(cq.Solid.makeCylinder(5 if m=='C_r'else 4,100-x,V(x,y,10),V(1,0,0)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1; cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(0,1,0),(-1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,0,20,1,(0,1,0)),cut_projection(s,1,55,1,(-1,0,0)),cut_projection(s,1,20,-1,(1,0,0)),cut_projection(s,0,75,1,(0,1,0)),cut_projection(s,1,15,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0386.step')
