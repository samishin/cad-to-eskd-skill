"""One independent civil stepped plate, two isolated pockets, only first lip traversed."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rounded_prism(origin,normal,xdir,dx,dy,r,length):
 w=cq.Workplane(cq.Plane(origin=V(*origin),normal=V(*normal),xDir=V(*xdir)))
 sk=cq.Sketch().rect(dx,dy)
 if r>0:sk=sk.vertices().fillet(r)
 return w.placeSketch(sk).extrude(length).val()
def blank(mut=None):
 s=cq.Solid.makeBox(120+(mut=='base_length'),80,18)
 if mut!='no_lip1':s=s.fuse(cq.Solid.makeBox(36+(mut=='lip1_width'),10+(mut=='lip1_length'),12+(mut=='lip1_height'),V(14+(mut=='lip1_shift'),0,18)))
 if mut!='no_lip2':s=s.fuse(cq.Solid.makeBox(36+(mut=='lip2_width'),10,7+(mut=='lip2_height'),V(72+(mut=='lip2_shift'),70,18)))
 return s.clean()
def model(path,mut=None):
 s=blank(mut)
 for i,(cx,cy,z,r) in enumerate([(32,32,7,4),(88,48,10,6)]):
  if i==0 and mut=='no_K1':continue
  if i==1 and mut=='no_K2':continue
  if i==0:
   cx+=mut=='K1_x';cy+=mut=='K1_y';z+=mut=='K1_depth';r+=mut=='K1_R'
  else:
   cx+=mut=='K2_x';cy+=mut=='K2_y';z-=mut=='K2_depth';r-=mut=='K2_R'
  s=s.cut(rounded_prism((cx,cy,z),(0,0,1),(1,0,0),40,40,r,32-z))
 if mut!='no_channel':
  if mut=='opposite_channel':
   s=s.cut(rounded_prism((88,81,19),(0,-1,0),(1,0,0),6,10,1,24))
  else:
   x=31+(mut=='channel_x');z=19+(mut=='channel_z');w=6+(mut=='channel_width');h=10+(mut=='channel_height');r=1.5 if mut=='channel_R' else 1
   end=10 if mut=='blocked_bridge' else 22
   s=s.cut(rounded_prism((x,-1,z),(0,1,0),(1,0,0),w,h,r,end+1))
 if mut=='connect_second':s=s.cut(cq.Solid.makeBox(20,8,7,V(50,35,11)))
 if mut=='hidden_void':s=s.cut(cq.Solid.makeBox(3,3,2,V(60,40,4)))
 if mut=='extra_channel':s=s.cut(rounded_prism((88,81,19),(0,-1,0),(1,0,0),6,10,1,24))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1 and shapes[0].isValid() and len(shapes[0].Solids())==1
 return shapes[0].Solids()[0]
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,5,-1,(1,0,0)),cut_projection(s,0,30,-1,(0,-1,0)),cut_projection(s,0,88,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0316.step')
