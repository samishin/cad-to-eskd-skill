import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector
RAW_SHA='1c3a73e39f98cc84f6595b4d98a71cd602cf346e87c89d9e835da1121a0b7219'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry']; outline=[list(p)for p in r['outline_xy']];outline[1][0]+=1 if m=='outline'else 0;h=19 if m=='thickness'else 18
 s=cq.Workplane('XY').polyline(outline).close().extrude(h).val()
 holes=[(79 if m=='C_shift'else 78,45,14,None)]
 for k in range(4 if m=='P_four'else 3):
  a=math.radians(k*(90 if m=='P_four'else 120)+(30 if m=='P_phase'else 0));holes.append((36+(1 if m=='P_shift'else 0)+16*math.cos(a),45+16*math.sin(a),4.5 if m=='P_d'else 3.5,'P'))
 for x,y in r['pattern_Q']['coordinates_xy']:holes.append((x+(1 if m=='Q_shift'else 0)+(4 if x==104 and m=='Q_swap'else -4 if x==132 and m=='Q_swap'else 0),y+(-4 if y==45 and m=='Q_swap'else 4 if y==65 and m=='Q_swap'else 0),3.5 if m=='Q_d'else 4.5,'Q'))
 for x,y,rad,tag in holes:
  z=3 if tag and m==tag+'_blind' else -1
  s=s.cut(cq.Solid.makeCylinder(rad,h+1,V(x,y,z)))
 p=V(75+(1 if m=='B_shift'else 0),80,18);ang=math.radians(0 if m=='B_vertical'else -30 if m=='B_mirror'else 30);d=V(math.sin(ang),0,-math.cos(ang));rad=4.5 if m=='B_d'else 4;dep=24 if m=='B_through'else 10 if m=='B_depth'else 9
 s=s.cut(cq.Solid.makeCylinder(rad,dep+6,p-d*6,d))
 if m=='B_conical':s=s.cut(cq.Solid.makeCone(rad,0,2,p+d*dep,d))
 s=s.clean();assert s.isValid() and len(s.Solids())==1,'one simple educational body';cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,45,1,(-1,0,0)),cut_projection(s,1,80,1,(-1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0364.step')
