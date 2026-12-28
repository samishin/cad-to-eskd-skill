"""Actual civil educational one-body rectangular networks; no pressure or use claim."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
RECT={'A':((0,124),(16,28),(14,24)),'B':((54,70),(0,88),(36,44)),'C':((0,124),(60,72),(14,24))}
CY={'D':(62,22,4,10),'E':(29,66,3.5,12)}
def model(path,mut=''):
 s=cq.Solid.makeBox(124,88,62)
 for k,orig in RECT.items():
  b=[list(z) for z in orig]
  if mut=='no_'+k:continue
  if mut==k+'_width':b[0 if k=='B' else 1][1]+=1
  if mut==k+'_height':b[2][1]+=1
  if mut==k+'_shift_z':b[2]=[z+1 for z in b[2]]
  if mut==k+'_shift_xy':
   i=0 if k=='B' else 1;b[i]=[z+1 for z in b[i]]
  if mut==k+'_blind':b[1 if k=='B' else 0][1]-=5
  if mut=='B_down' and k=='B':b[2]=[16,24]
  if mut=='C_open_side' and k=='C':b[1]=[70,88]
  s=s.cut(cq.Solid.makeBox(*(z[1]-z[0] for z in b),V(*(z[0] for z in b))))
 for k,(x,y,r,z) in CY.items():
  if mut=='no_'+k:continue
  if mut=='D_swap_group' and k=='D':y=66
  if mut=='D_wrong_x' and k=='D':x=68
  if mut=='E_wrong_x' and k=='E':x=30
  if mut=='E_wrong_y' and k=='E':y=65
  if mut==k+'_radius':r+=.5
  if mut==k+'_depth':z-=1
  if mut=='D_stops' and k=='D':z=28
  if mut=='E_bottom_open' and k=='E':z=0
  s=s.cut(cq.Solid.makeCylinder(r,62-z,V(x,y,z)))
  if mut==k+'_cone':s=s.cut(cq.Solid.makeCone(0,r,2,V(x,y,z-2)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1;return ss[0].Solids()[0]
def views(s):
 return {'F':hlr(s,(0,-1,0),(1,0,0)),'T':hlr(s,(0,0,1),(1,0,0)),'L':hlr(s,(-1,0,0),(0,-1,0)),
         'A':cut_projection(s,1,22,-1,(1,0,0)),'B':cut_projection(s,1,66,-1,(1,0,0)),'C':cut_projection(s,0,62,1,(0,1,0))}
if __name__=='__main__':model(ROOT/'SPURV-0349.step')
