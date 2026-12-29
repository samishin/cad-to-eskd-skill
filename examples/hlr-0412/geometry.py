import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='02ff78891d883919ce984b482e3d9e0282df0fb580fda8b8843cd4d56e656104'
PROOF=json.loads((ROOT/'analytic-source-proof.json').read_text())
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def prism(points,d):return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(*p)for p in points+[points[0]]]),[],V(*d))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);s=cyl(6,0,24).fuse(cyl(14,24,34)).clean()
 xbar=PROOF['A_centroid_x_mm'];mean=PROOF['A_mean_plane_z_for_same_volume_traps']
 f=lambda x:mean-.2*(x-xbar)if m=='A_reverse_centroid'else mean if m=='A_flat_centroid'else 30+.3*(x-6)if m=='wrong_A_slope'else 30+.2*(x-6)
 a=5 if m=='wrong_cap_boundary'else 6
 A=prism([(a,-20,f(a)),(20,-20,f(20)),(20,-20,40),(a,-20,40)],(0,40,0))
 g=lambda y:31+.1*y if m=='B_slope_mirror'else 31-.1*y
 B=prism([(-20,-20,g(-20)),(-20,20,g(20)),(-20,20,40),(-20,-20,40)],(14,0,0))
 if m=='mirror_reliefs':
  A=A.mirror('YZ');B=B.mirror('YZ')
 if m!='missing_A':s=s.cut(A)
 if m!='missing_B':s=s.cut(B)
 lo,hi=(-5,1)if m=='C_mirror'else(-1,5)
 rad=2.5 if m=='wrong_C_radius'else 2;floor=24 if m=='C_through'else 28 if m=='wrong_C_floor'else 29
 if m!='missing_C':
  C=cyl(rad,floor,34,0,lo).fuse(cyl(rad,floor,34,0,hi),cq.Solid.makeBox(2*rad,hi-lo,34-floor,V(-rad,lo,floor))).clean()
  s=s.cut(C)
 z=12 if m=='groove_shift'else 10;r=4.5 if m=='wrong_groove_root'else 5
 G=cyl(7,z,z+3).cut(cyl(r,z,z+3))
 if m=='partial_groove':G=G.intersect(cq.Solid.makeBox(14,7,3,V(-7,0,z)))
 s=s.cut(G).clean();assert s.isValid()and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,-10,1,(0,1,0)),cut_projection(s,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0412.step')
