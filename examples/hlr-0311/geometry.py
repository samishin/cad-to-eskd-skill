import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def validate_authority(path=ROOT/'requirements.json'):
 if sha(path)!='cbfdf3af1c64be99b0ac1c9bad8497f2974b38162dc9ac86848ecc8efcba78fe':raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(Path(path).read_text())
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cq.Solid.makeCylinder(40 if m!='outer' else 41,18).cut(cq.Solid.makeCylinder(10 if m!='bore' else 11,18))
 if m!='boss_missing':s=s.fuse(cq.Solid.makeCylinder(6 if m!='boss_dia' else 7,4 if m!='boss_height' else 5,V(0,19 if m!='boss_shift' else 20,18)))
 for i,(x,y,r1,r2,z) in enumerate([(30,0,14,3,6),(-18,-14,8,2,10)],1):
  if m==f'P{i}_missing':continue
  if m=='swap':r1,r2,z=(8,2,10) if i==1 else (14,3,6)
  if m=='closed' and i==1:x=24
  if m=='P1_shift' and i==1:y=2
  if m=='P1_depth' and i==1:z=5
  if m=='P1_opening' and i==1:r1=15
  if m=='P1_floor' and i==1:r2=4
  if m=='P2_depth' and i==2:z=9
  if m=='P2_opening' and i==2:r1=9
  if m=='P2_floor' and i==2:r2=3
  if m=='P2_mirror' and i==2:y=14
  if m=='P2_through' and i==2:z=0
  cut=cq.Solid.makeCone(r2,r1,18-z,V(x,y,z),V(0,0,1));s=s.cut(cut)
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,-18,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0311.step')
