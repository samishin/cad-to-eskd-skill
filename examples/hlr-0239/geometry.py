"""One educational shaft, real extruded eccentric ellipse and independent circular end recess."""
from pathlib import Path
import math,json,sys,hashlib
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,a,b,y=0,z=0):return cq.Solid.makeCylinder(r,b-a,V(a,y,z),V(1,0,0))
def model(p,mutation=None):
 x1=22+(mutation=='step_x');x2=72+(mutation=='step2_x');L=100+(mutation=='length')
 rr=27+.5*(mutation=='outer_d')
 s=cyl(20,0,x1).fuse(cyl(rr,x1,x2)).fuse(cyl(22,x2,L))
 cy=3+(mutation=='ellipse_y');cz=-2+(mutation=='ellipse_z');ay=8+.5*(mutation=='ellipse_a');az=5+.5*(mutation=='ellipse_b')
 if mutation=='ellipse_swap':ay,az=az,ay
 pl=cq.Plane(origin=V(-1,cy,cz),xDir=V(0,1,0),normal=V(1,0,0))
 w=cq.Workplane(pl).ellipse(ay,az).extrude(L+2).val();s=s.cut(w)
 dep=12+(mutation=='round_depth');rd=12+.5*(mutation=='round_d');off=1*(mutation=='round_offset')
 s=s.cut(cyl(rd,-1,dep,off,0))
 x=37+(mutation=='slot_x');width=8+(mutation=='slot_width');floor=23+(mutation=='slot_floor');ln=24+(mutation=='slot_length');y=-width/2+(mutation=='slot_offset')
 s=s.cut(cq.Solid.makeBox(ln,width,10,V(x,y,floor))).clean()
 assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(p));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,49,1,(0,1,0)),cut_projection(s,0,6,1,(0,1,0))
if __name__=='__main__':
 p=ROOT/'SPURV-0239.step';model(p);s=read(p)
 for f in s.Faces():print(f.geomType(),f.Area(),f.Center())
