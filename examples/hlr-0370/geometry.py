import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='9b8ffeaa0cb6a54784b7432f246c75f2322351f4f670bdeee8413cdf7ba264c8'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def prism(poly,x,h):
 w=cq.Wire.makePolygon([V(x,y,z)for y,z in poly]+[V(x,*poly[0])]);return cq.Solid.extrudeLinear(w,[],V(h,0,0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];outer=[list(q)for q in r['outer_polygon_yz']];B=[list(q)for q in r['longitudinal_B']['polygon_yz']]
 if m=='outer_vertex':outer[3][0]=46
 if m=='outer_slope':outer[2][1]=31
 if m=='outer_rect':outer=[[0,0],[60,0],[60,42],[0,42]]
 if m=='B_shape':B[2][0]=47
 if m=='B_shift':B=[[y+1,z]for y,z in B]
 if m=='B_flip':B=[[79-y,z]for y,z in B][::-1]
 s=prism(outer,0,101 if m=='length'else 100)
 if m!='A_missing':s=s.cut(cq.Solid.makeCylinder(8 if m=='A_d'else 7,103,V(-1,16 if m=='A_shift'else 27 if m=='A_connect'else 15,21 if m=='A_z'else 22),V(1,0,0)))
 if m!='B_missing':s=s.cut(prism(B,-1,96 if m=='B_blind'else 103))
 if m!='D_missing':
  x=92 if m=='D_mirror'else 0;h=9 if m=='D_depth'else 8;y=31 if m=='D_narrow'else 28;z=8 if m=='D_z'else 7
  s=s.cut(cq.Solid.makeBox(h,51-y,25-z,V(x,y,z)))
 if m!='C_missing':
  x=18 if m=='C_shift'else 0 if m=='C_open'else 12;h=70;Y=25 if m=='C_y'else 24;z=20 if m=='C_connect'else 37 if m=='C_depth'else 36
  s=s.cut(cq.Solid.makeBox(h,10 if m=='C_width'else 11,43-z,V(x,Y,z)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1,'one actual civil educational body';cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,0,4,1,(0,1,0)),cut_projection(s,0,50,1,(0,1,0)),cut_projection(s,0,90,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0370.step')
