import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops,sample
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def validate_authority(path=ROOT/'requirements.json'):
 if sha(path)!='867a8bc4645773a5d8ecf18493f95616db85450f4848fe4be6b73eecb9e99145':raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(Path(path).read_text())
def wire(pts):return cq.Wire.makePolygon(pts+[pts[0]])
def frame(rise=28):
 u=V(56,0,rise).normalized();v=V(0,1,0);n=u.cross(v);o=V(44,0,18);return o,u,v,n
def local(o,u,v,a,b):return o+u*a+v*b
def arc_cut(o,u,v,ctr,rr,rad,a,b,flat=False):
 n=u.cross(v);c=local(o,u,v,*ctr);t=math.radians(a);r=u*math.cos(t)+v*math.sin(t);p=c+r*rr;tan=n.cross(r)
 if flat:
  w=wire([p-r*rad-n*rad,p+r*rad-n*rad,p+r*rad+n*rad,p-r*rad+n*rad])
 else:w=cq.Wire.makeCircle(rad,p,tan)
 return cq.Solid.revolve(w,[],b-a,c,c+n)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 rise=29 if m=='slope' else 28
 l=101 if m=='length' else 100;w=61 if m=='width' else 60
 wr=wire([V(0,0,0),V(l,0,0),V(l,0,18+rise),V(44,0,18),V(0,0,18)])
 s=cq.Solid.extrudeLinear(wr,[],V(0,w,0)).clean()
 o=V(0,0,18);u=V(1,0,0);v=V(0,1,0)
 if m!='P1_missing':
  rr=16 if m=='P1_path' else 15;rad=4.5 if m=='P1_radius' else 4;ctr=(15,31 if m=='P1_shift' else 30)
  a=-90;b=5 if m=='P1_angle' else 0
  cut=arc_cut(o,u,v,ctr,rr,rad,a,b,m=='flat_P1')
  if m!='P1_no_exit':
   y=ctr[1]-rr+(1 if m=='P1_nontangent' else 0)
   cut=cut.fuse(cq.Solid.makeCylinder(rad,21,V(-6,y,18),u))
  if m=='P1_extra_exit':cut=cut.fuse(cq.Solid.makeCylinder(rad,35,V(ctr[0]+rr,ctr[1],18),v))
  s=s.cut(cut)
 if m!='P2_missing':
  o,u,v,n=frame(rise);rr=13 if m=='P2_path' else 12;rad=3.5 if m=='P2_radius' else 3;ctr=(26 if m=='P2_shift' else 25,35)
  cut=arc_cut(o,u,v,ctr,rr,rad,180,275 if m=='P2_angle' else 270,m=='flat_P2')
  if m=='P2_exit':cut=cut.fuse(cq.Solid.makeCylinder(rad,40,local(o,u,v,ctr[0]-rr,ctr[1]),v))
  s=s.cut(cut)
 if m=='connect':
  o,u,v,n=frame(rise);p=V(29.8,29.8,16.5);q=local(o,u,v,25-12/math.sqrt(2),35-12/math.sqrt(2))-n*1.5;d=(q-p).normalized();s=s.cut(cq.Solid.makeCylinder(1.5,(q-p).Length+1,p-d*.5,d))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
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
 o,u,v,n=frame()
 # P2 cut is normal to tangent at central azimuth 225°; local radial basis oriented + radial, up +surface normal.
 a=math.radians(225);r=u*math.cos(a)+v*math.sin(a);t=n.cross(r);p=local(o,u,v,25,35)+r*12
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,n.toTuple(),u.toTuple()),cut_projection(s,0,8,1,(0,1,0)),arbitrary_cut(s,p,-t,r)
if __name__=='__main__':make_model(ROOT/'SPURV-0315.step')
