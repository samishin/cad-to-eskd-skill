import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops,sample
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def validate_authority(path=ROOT/'requirements.json'):
 if sha(path)!='f4b247447daf6fafe92ea39ab4121183ee13e521851a3f5b2f31da91dd5bc51d':raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(Path(path).read_text())
def wire(pts):return cq.Wire.makePolygon(pts+[pts[0]])
def pol(cx,cy,r,a,z):
 t=math.radians(a);return V(cx+r*math.cos(t),cy+r*math.sin(t),z)
def law(a,amp=3,phase=20):return 28+amp*math.sin(math.radians(2*a+phase))
def spline_edge(offset,z,amp,phase,a0,a1,reverse=False):
 # STEP spline approximation to analytic master; independently sample actual curve error.
 N=max(20,math.ceil(a1-a0));aa=[a0+(a1-a0)*i/N for i in range(N+1)]
 if reverse:aa=aa[::-1]
 pts=[pol(0,0,law(a,amp,phase)+offset,a,z) for a in aa]
 return cq.Edge.makeSpline(pts,tol=1e-8),pts[0],pts[-1]
def upper_wire(m=None):
 z=14 if m!='upper_depth' else 13
 amp=3.5 if m=='upper_amplitude' else 3;phase=26 if m=='upper_phase' else 20
 a0=-80 if m!='upper_start' else -78;a1=65 if m!='upper_end' else 68;off=3.2 if m=='upper_width' else 3
 e0,a,b=spline_edge(off,z,amp,phase,a0,a1);e1,c,d=spline_edge(-off,z,amp,phase,a0,a1,True)
 return cq.Wire.assembleEdges([e0,cq.Edge.makeLine(b,c),e1,cq.Edge.makeLine(d,a)]),z
def arc(cx,cy,r,a,b,z):return cq.Edge.makeThreePointArc(pol(cx,cy,r,a,z),pol(cx,cy,r,(a+b)/2,z),pol(cx,cy,r,b,z))
def lower_wire(m=None, z=-1):
 # True two circular arcs tangent at (-16,4); profile sides exchange inner/outer radius at seam.
 w=2.4 if m=='lower_width' else 2;rr=20 if m!='lower_radius' else 21
 # second center is recomputed to keep tangency for changed radius mutant.
 c2=-16+rr;y2=4 if m!='lower_tangent' else 4.5;end=90 if m!='lower_end' else 85
 a=pol(-32,4,16-w,-90,z);b=pol(-32,4,16-w,0,z);c=pol(c2,y2,rr+w,180,z);d=pol(c2,y2,rr+w,end,z)
 e=pol(c2,y2,rr-w,end,z);f=pol(c2,y2,rr-w,180,z);g=pol(-32,4,16+w,0,z);h=pol(-32,4,16+w,-90,z)
 edges=[arc(-32,4,16-w,-90,0,z)]
 if (b-c).Length>1e-7:edges+=[cq.Edge.makeLine(b,c)]
 edges += [arc(c2,y2,rr+w,180,end,z),cq.Edge.makeLine(d,e),arc(c2,y2,rr-w,end,180,z)]
 if (f-g).Length>1e-7:edges+=[cq.Edge.makeLine(f,g)]
 edges += [arc(-32,4,16+w,0,-90,z),cq.Edge.makeLine(h,a)]
 return cq.Wire.assembleEdges(edges)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cq.Solid.makeCylinder(61 if m=='outer' else 60,18).cut(cq.Solid.makeCylinder(11 if m=='bore' else 10,18))
 if m!='upper_missing':
  if m=='upper_copied':w=lower_wire(z=14);z=14
  else:w,z=upper_wire(m)
  s=s.cut(cq.Solid.extrudeLinear(w,[],V(0,0,19-z)))
 if m!='lower_missing':
  if m=='lower_copied':
   w,_=upper_wire();w=w.translate(V(0,0,-15))
  else:w=lower_wire(m)
  s=s.cut(cq.Solid.extrudeLinear(w,[],V(0,0,7 if m=='lower_depth' else 6)))
 if m=='upper_closed':
  # Finite radial band forced closed by adding separate sector from remaining angles.
  z=14;e0,a,b=spline_edge(3,z,3,20,65,280);e1,c,d=spline_edge(-3,z,3,20,65,280,True)
  w=cq.Wire.assembleEdges([e0,cq.Edge.makeLine(b,c),e1,cq.Edge.makeLine(d,a)]);s=s.cut(cq.Solid.extrudeLinear(w,[],V(0,0,5)))
 if m=='connected':
  # Deliberate actual oblique connection between the distinct voids (not a third isolated hole).
  p=V(-16,4,2);q=pol(0,0,law(45),45,16);d=(q-p).normalized();s=s.cut(cq.Solid.makeCylinder(1.2,(q-p).Length+1,p-d*.5,d))
 s=s.clean();assert s.isValid() and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def arbitrary_cut(s,p,t,x):
 from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
 from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
 y=t.cross(x)
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*p.toTuple()),gp_Dir(*t.toTuple())),False);op.Build();assert op.IsDone()
 edges=cq.Shape.cast(op.Shape()).Edges();sec=[[(q.dot(x),q.dot(y)) for q in sample(e)] for e in edges]
 wr=wire([p+x*a+y*b for a,b in [(-200,-200),(200,-200),(200,200),(-200,200)]])
 remain=s.intersect(cq.Solid.extrudeLinear(wr,[],-t*200)).clean();assert remain.isValid() and remain.Solids()
 return {'section':sec,'full':hlr(remain,t.toTuple(),x.toTuple()),'origin':p.toTuple(),'normal':t.toTuple(),'xdir':x.toTuple()}
def views(s):
 rr=V(1/math.sqrt(2),1/math.sqrt(2),0);nn=V(1/math.sqrt(2),-1/math.sqrt(2),0)
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),arbitrary_cut(s,V(0,0,0),nn,rr),cut_projection(s,1,4,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0326.step')
