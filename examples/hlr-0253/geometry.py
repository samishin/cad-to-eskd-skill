"""One independently authored civil housing with two disconnected cavities."""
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
def model(path,mut=None):
 s=cq.Solid.makeBox(112,72,48)
 for i,(x0,x1,y0,y1,z,r) in enumerate([(12,49,13,59,16,4),(61,100,17,55,23,6)]):
  if i==0 and mut=='left_depth':z+=1
  if i==1 and mut=='right_depth':z-=1
  if i==0 and mut=='left_radius':r=5
  if i==1 and mut=='right_radius':r=4
  if i==0 and mut=='square':r=0
  if i==1 and mut=='right_x':x0+=1;x1+=1
  if i==0 and mut=='left_y':y0+=1;y1+=1
  if i==0 and mut=='bottom_through':z=-1
  s=s.cut(rounded_prism(((x0+x1)/2,(y0+y1)/2,z),(0,0,1),(1,0,0),x1-x0,y1-y0,r,50-z))
 x0,x1,z0,z1,r=18,42,24,38,3
 if mut=='window_x':x0+=1;x1+=1
 if mut=='window_z':z0+=1;z1+=1
 if mut=='window_radius':r=2
 if mut!='no_window':s=s.cut(rounded_prism(((x0+x1)/2,-1,(z0+z1)/2),(0,1,0),(1,0,0),x1-x0,z1-z0,r,12 if mut=='shallow_window' else 15))
 if mut=='connect':s=s.cut(cq.Solid.makeBox(15,9,10,V(48,30,30)))
 if mut=='remove_partition':s=s.cut(cq.Solid.makeBox(15,20,20,V(48,26,29)))
 if mut=='second_window':s=s.cut(rounded_prism((80,-1,31),(0,1,0),(1,0,0),20,12,2,20))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1 and shapes[0].isValid() and len(shapes[0].Solids())==1
 return shapes[0].Solids()[0]
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,36,-1,(1,0,0)),cut_projection(s,0,30,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0253.step')
