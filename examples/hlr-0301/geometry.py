"""One independently authored civil housing with opposed open cavities and disjoint bosses."""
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
def ellipse_prism(center,rx,rz,length):
 p=cq.Plane(origin=V(*center),normal=V(0,-1,0),xDir=V(1,0,0))
 return cq.Workplane(p).ellipse(rx,rz).extrude(length).val()
def model(path,mut=None):
 s=cq.Solid.makeBox(120,80,50)
 if mut!='no_front':
  s=s.cut(rounded_prism((31+(mut=='front_shift'),-1,25+(mut=='front_z')),(0,1,0),(1,0,0),42+(mut=='front_width'),30,5+(mut=='front_radius'),31+(mut=='front_depth')))
 if mut!='no_rear':
  s=s.cut(ellipse_prism((92+(mut=='rear_shift'),81,25+(mut=='rear_z')),16+(mut=='rear_a'),13+(mut=='rear_b'),31+(mut=='rear_depth')))
 s=s.fuse(cq.Solid.makeCylinder(11+(mut=='top_R'),12+(mut=='top_height'),V(30+(mut=='top_shift'),55+(mut=='top_y'),50),V(0,0,1)))
 if mut!='no_rear_boss':s=s.fuse(cq.Solid.makeCylinder(11+(mut=='rear_boss_R'),10+(mut=='rear_boss_height'),V(20+(mut=='rear_boss_x'),80,25+(mut=='rear_boss_z')),V(0,1,0)))
 th=math.radians(20+5*(mut=='incline_angle'));n=V(math.cos(th),0,math.sin(th));C=V(120,22+(mut=='incline_y'),22+(mut=='incline_z'))
 s=s.fuse(cq.Solid.makeCylinder(9+(mut=='incline_R'),24+(mut=='incline_length'),C-n*6,n))
 if mut=='connect':s=s.cut(cq.Solid.makeBox(42,25,10,V(48,27,20)))
 if mut=='hidden_void':s=s.cut(cq.Solid.makeBox(2,2,2,V(60,40,5)))
 if mut=='close_front':s=s.fuse(cq.Solid.makeBox(42,2,30,V(10,0,10)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1 and shapes[0].isValid() and len(shapes[0].Solids())==1
 return shapes[0].Solids()[0]
N=(math.cos(math.radians(20)),0,math.sin(math.radians(20)))
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,1,0),(-1,0,0)),cut_projection(s,1,22,-1,(1,0,0)),cut_projection(s,0,92,-1,(0,-1,0)),hlr(s,N,(0,1,0)),cut_projection(s,0,25,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0301.step')
