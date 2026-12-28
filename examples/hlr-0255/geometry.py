from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def make_model(path,m=None):
 s=box(-55,-37,0,55.5 if m=='length' else 55,37.5 if m=='width' else 37,36.5 if m=='height' else 36)
 c=[[-32,-8,7,-1,38],[-4,-8,9,-1,38],[30,13,6,18,20]]
 for i in range(3):
  if m==f'center_x{i+1}':c[i][0]+=.5
  if m==f'center_y{i+1}':c[i][1]+=.5
  if m==f'diameter{i+1}':c[i][2]+=.3
 if m=='swapped_diameter':c[0][2],c[1][2]=c[1][2],c[0][2]
 if m=='bore3_mirror':c[2][1]=-13
 if m=='blind_depth':c[2][3]=17.5
 if m=='bore3_through':c[2][3]=-1;c[2][4]=38
 if m=='bore3_wrong_side':c[2][3]=-1;c[2][4]=19
 if m=='bore1_blind':c[0][3]=1
 for i,(x,y,r,z,h) in enumerate(c):
  if m=='missing_bore3' and i==2:continue
  s=s.cut(cq.Solid.makeCylinder(r,h,V(x,y,z)))
 x0,x1,y0,y1,z0,z1=-42,7,-38,-4,10,22
 if m=='window_x':x0+=.5;x1+=.5
 if m=='window_width':x1+=.5
 if m=='window_depth':y1+=.5
 if m=='window_height':z1+=.5
 if m=='window_z':z0+=.5;z1+=.5
 if m=='window_disconnect_2':x1=-15
 if m=='window_connect_3':x1=32;y1=14
 if m=='window_closed':y0=-36.5
 if m!='missing_window':s=s.cut(box(x0,y0,z0,x1,y1,z1))
 s=s.clean();assert s.isValid() and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,-8,-1,(1,0,0)),cut_projection(s,2,20,1,(1,0,0)),cut_projection(s,0,30,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0255.step')
