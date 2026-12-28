import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops,sample
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def validate_authority(path=ROOT/'requirements.json'):
 # Fixed educational profile, not a dynamic model. Refuse every different revision before output.
 if sha(path)!='fc670640cfbe70777c1c5276b94ddcdb81c9fa98f5f9d9655f250bb390bf0cbe':raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(Path(path).read_text())
def frame(theta,r=45):
 a=math.radians(theta);return V(35+r*math.sin(a),0,r*(1-math.cos(a))),V(math.cos(a),0,math.sin(a)),V(-math.sin(a),0,math.cos(a))
def wire(pts):return cq.Wire.makePolygon(pts+[pts[0]])
def local_prism(p,t,n,u0,u1,y0,y1,z0,z1):
 b=V(0,1,0);w=wire([p+t*u+b*y+n*z0 for u,y in [(u0,y0),(u1,y0),(u1,y1),(u0,y1)]])
 return cq.Solid.extrudeLinear(w,[],n*(z1-z0))
def sector(r,h,w0,w1,ang0,ang1):
 p,t,n=frame(ang0,r);b=V(0,1,0);c=V(35,0,r)
 wr=wire([p+b*y+n*z for y,z in [(w0,-h/2),(w1,-h/2),(w1,h/2),(w0,h/2)]])
 return cq.Solid.revolve(wr,[],ang1-ang0,c,c+V(0,-1,0))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 r=46 if m=='radius_wrong' else 45;h=3.8 if m=='thickness_wrong' else 3.5;ang=58 if m=='angle_wrong' else 60;l=27 if m=='length2_wrong' else 26
 p,t,n=frame(ang,r);s=local_prism(V(0,0,0),V(1,0,0),V(0,0,1),0,35,-15,15,-h/2,h/2).fuse(sector(r,h,-15,15,0,ang)).fuse(local_prism(p,t,n,0,l,-15,15,-h/2,(h/2+.25 if m=='local_thickness' else h/2)))
 if m!='S1_missing':
  y=-5 if m!='slot_mirror' else 5;w=4 if m!='S1_width' else 4.4;depth=12 if m!='S1_depth' else 13
  if m=='swap_slots':c=local_prism(V(0,0,0),V(1,0,0),V(0,0,1),-1,9,3,9,-4,4)
  elif m=='S1_square':c=local_prism(V(0,0,0),V(1,0,0),V(0,0,1),-1,depth,y-w,y+w,-4,4)
  else:c=local_prism(V(0,0,0),V(1,0,0),V(0,0,1),-1,depth-w,y-w,y+w,-4,4).fuse(cq.Solid.makeCylinder(w,8,V(depth-w,y,-4)))
  s=s.cut(c)
 if m!='S2_missing':
  y=5 if m=='S2_shift' else 6;w=3.5 if m=='S2_width' else 3;dep=10 if m=='S2_depth' else 9
  c=local_prism(p,t,n,l-dep,l+1,y-w,y+w,-4,4)
  if m=='swap_slots':c=local_prism(p,t,n,l-8,l+1,-9,-1,-4,4).fuse(cq.Solid.makeCylinder(4,8,p+t*(l-8)+V(0,-5,0)-n*4,n))
  s=s.cut(c)
 if m!='step_missing':
  y0,y1=(10,16) if m!='step_other_side' else (-16,-10)
  if m=='step_width':y0=9.5
  a,b=(23,40) if m=='step_start' else ((22,42) if m=='step_end' else (22,40));s=s.cut(sector(r,8,y0,y1,a,b))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')

def normal_cut(s,theta,where='bend',station=0,observer=1):
 # True full projection retained on one side of arbitrary normal plane, not a diagram.
 from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
 from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
 if where=='first':p,t,n=V(station,0,0),V(1,0,0),V(0,0,1)
 else:
  p,t,n=frame(theta)
  if where=='last':p=p+t*station
 t=t*observer;b=V(0,observer,0);up=t.cross(b)
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*p.toTuple()),gp_Dir(*t.toTuple())),False);op.Build();assert op.IsDone()
 edges=cq.Shape.cast(op.Shape()).Edges();sec=[[(q.dot(b),q.dot(up)) for q in sample(e)] for e in edges]
 # physical retained solid by prism of local half-space with normal -t; use exact oriented working plane.
 wr=wire([p+b*u+up*v for u,v in [(-150,-150),(150,-150),(150,150),(-150,150)]])
 remain=s.intersect(cq.Solid.extrudeLinear(wr,[],-t*200)).clean();assert remain.isValid() and remain.Solids()
 return {'section':sec,'full':hlr(remain,t.toTuple(),b.toTuple()),'origin':p.toTuple(),'normal':t.toTuple(),'actual_edges':edges}
def views(s):
 p,t,n=frame(60);return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,n.toTuple(),t.toTuple()),normal_cut(s,0,'first',20),normal_cut(s,30,'bend'),normal_cut(s,60,'last',22)
if __name__=='__main__':make_model(ROOT/'SPURV-0308.step')
