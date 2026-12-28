"""One real civil block: same nominal bore diameters, three distinct physical bottoms."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bore(cx,cy,r,z,bottom,mut=None):
 s=cq.Solid.makeCylinder(r,33-z,V(cx,cy,z))
 if bottom=='cone':
  h=r+(1 if mut=='cone_height' else 0)
  s=s.fuse(cq.Solid.makeCone(0,r,h,V(cx,cy,z-h)))
 if bottom=='sphere':
  sr=r+(.5 if mut=='sphere_radius' else 0)
  # This deliberate mutation gives a different meridian radius, still a real spherical bottom.
  s=s.fuse(cq.Solid.makeSphere(sr,V(cx,cy,z),angleDegrees1=-90,angleDegrees2=0))
 return s.clean()
def model(path,mut=None):
 s=cq.Solid.makeBox(120+(mut=='plate_length'),80+(mut=='plate_width'),32+(mut=='plate_height'))
 for i,(cx,cy,r,z,bottom) in enumerate([(24,24,8,20,'flat'),(65,40,8,22,'cone'),(96,60,8,20,'sphere')]):
  key='O'+str(i+1)
  if mut=='no_'+key:continue
  cx+=mut==key+'_x';cy+=mut==key+'_y';r+=.5*(mut==key+'_diameter');z-=mut==key+'_depth'
  if mut=='common_depth':z=20
  if mut=='swap_cone_sphere' and i in (1,2):bottom='sphere' if i==1 else 'cone'
  if mut=='all_flat':bottom='flat'
  if mut=='O1_cone' and i==0:bottom='cone'
  if mut=='O2_flat' and i==1:bottom='flat'
  if mut=='O3_flat' and i==2:bottom='flat'
  if mut=='O3_cone' and i==2:bottom='cone'
  if mut==key+'_through':bottom='flat';z=-1
  s=s.cut(bore(cx,cy,r,z,bottom,mut if i==1 and mut=='cone_height' or i==2 and mut=='sphere_radius' else None))
 if mut!='no_pocket':
  x0=4 if mut=='closed_side_pocket' else -1
  x1=14 if mut=='disconnected_pocket' else 69 if mut=='connect_wrong' else 28
  y0=36 if mut=='connect_wrong' else 20+(mut=='pocket_y')
  w=8+(mut=='pocket_width');z=27-(mut=='pocket_depth')
  s=s.cut(cq.Solid.makeBox(x1-x0,w,33-z,V(x0,y0,z)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1
 return ss[0].Solids()[0]
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,24,-1,(1,0,0)),cut_projection(s,1,40,-1,(1,0,0)),cut_projection(s,1,60,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0345.step')
