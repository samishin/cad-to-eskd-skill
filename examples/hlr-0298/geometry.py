"""One civil partial three-wall formed shell, independent analytical radii."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bend(r,t,h,span,origin,udir,normal,angle=90):
 a=math.radians(angle);zc=r+t
 def p(rad,theta):return(rad*math.sin(theta),zc-rad*math.cos(theta))
 q0=p(r,a);q1=p(r+t,a);qmid0=p(r,a/2);qmid1=p(r+t,a/2)
 run=h-zc;d=(math.cos(a),math.sin(a))
 e0=(q0[0]+run*d[0],q0[1]+run*d[1]);e1=(q1[0]+run*d[0],q1[1]+run*d[1])
 pl=cq.Plane(origin=origin,xDir=udir,normal=normal)
 return cq.Workplane(pl).moveTo(*p(r,0)).threePointArc(qmid0,q0).lineTo(*e0).lineTo(*e1).lineTo(*q1).threePointArc(qmid1,p(r+t,0)).close().extrude(span).val()
def model(path,mut=None):
 t=2.2 if mut=='thickness' else 2.;base=cq.Solid.makeBox(120+(mut=='base_length'),85,t)
 rows=[['N',18,104,34,3,90],['E',8,72,26,5,90],['W',15,62,20,4,90]]
 changes={'north_start':(0,1,19),'north_end':(0,2,105),'north_height':(0,3,33),'north_radius':(0,4,4),'east_start':(1,1,9),'east_end':(1,2,71),'east_height':(1,3,27),'east_radius':(1,4,4),'east_angle':(1,5,85),'west_start':(2,1,16),'west_end':(2,2,63),'west_height':(2,3,21),'west_radius':(2,4,5),'west_angle':(2,5,95),'close_NE':(0,2,120),'close_NW':(0,1,0)}
 if mut in changes:i,j,v=changes[mut];rows[i][j]=v
 if mut=='east_shift':rows[1][1]+=1;rows[1][2]+=1
 if mut=='west_shift':rows[2][1]-=1;rows[2][2]-=1
 if mut=='swap_reliefs':rows[1][1:3]=[15,62];rows[2][1:3]=[8,72]
 s=base
 for side,a,b,h,r,ang in rows:
  if side=='W' and mut=='no_west':continue
  if side=='N':origin=(a,85,0);u=(0,1,0);n=(1,0,0)
  elif side=='E':origin=(120,b,0);u=(1,0,0);n=(0,-1,0)
  else:origin=(0,a,0);u=(-1,0,0);n=(0,1,0)
  s=s.fuse(bend(r,t,h,b-a,origin,u,n,ang))
 if mut=='join_NE':
  # Deliberate actual physical bridge joins two vertical wall end regions.
  s=s.fuse(cq.Solid.makeBox(23,2,2,V(103,70,10))).fuse(cq.Solid.makeBox(2,18,2,V(103,71,10)))
 if mut=='join_NW':
  s=s.fuse(cq.Solid.makeBox(24,2,2,V(-5,60,10))).fuse(cq.Solid.makeBox(2,28,2,V(17,61,10)))
 if mut=='bridge':s=s.fuse(cq.Solid.makeBox(2,13,5,V(118,72,0)))
 if mut=='hidden_hole':s=s.cut(cq.Solid.makeCylinder(1,4,V(60,40,-1)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1 and shapes[0].isValid() and len(shapes[0].Solids())==1
 return shapes[0].Solids()[0]
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,0,55,-1,(0,-1,0)),cut_projection(s,1,40,-1,(1,0,0)),cut_projection(s,1,12,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0298.step')
