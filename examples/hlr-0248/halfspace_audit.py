"""Independent imported-solid cut partition and retained-side membership witnesses."""
import json,math
from pathlib import Path
from geometry import ROOT,read,sha,cq,V
from check_model import REQ,SPEC,ctr,tangent,REQHASH
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN
def run(p):
 assert sha(ROOT/'requirements.json')==REQHASH
 s=read(p);results=[]
 for spec,x in zip(SPEC,[21,63]):
  c=ctr(spec,x);t=tangent(spec,x);rad=V(0,c.y,c.z).normalized();b=t.cross(rad)
  # Independently partition via splitter and choose by signed center location.
  cutter=cq.Workplane(cq.Plane(origin=c,xDir=rad,normal=t)).rect(400,400).extrude(200).val()
  split=s.split(cutter);assert split.isValid() and len(split.Solids())==2
  left,right=sorted(split.Solids(),key=lambda z:(z.Center()-c).dot(t))
  assert (left.Center()-c).dot(t)<0<(right.Center()-c).dot(t)
  total=left.Volume()+right.Volume();assert abs(total-s.Volume())<.05
  normals=[]
  for shape,sgn in ((left,1),(right,-1)):
   cap=[f for f in shape.Faces() if f.geomType()=='PLANE' and abs((f.Center()-c).dot(t))<1e-5 and abs(abs(f.normalAt().dot(t))-1)<1e-6]
   assert len(cap)==2 and all(f.normalAt().dot(t)*sgn>1-1e-6 for f in cap),'wrong cut face normal'
   normals.append([f.normalAt().dot(t) for f in cap])
  def inside(shape):
   q=BRepClass3d_SolidClassifier(shape.wrapped)
   def fun(v):
    q.Perform(v.toPnt(),1e-6)
    return q.State()==TopAbs_IN or q.IsOnAFace()
   return fun
  whole,neg,pos=map(inside,(s,left,right));counts=[0,0,0]
  for xx in (5,15,28,40,52,68,82):
   for r in (15,23,27,34):
    for deg in range(0,360,24):
     phi=math.radians(deg);v=V(xx,r*math.cos(phi),r*math.sin(phi));d=(v-c).dot(t)
     if abs(d)<.15:continue
     m=whole(v);a,z=neg(v),pos(v)
     assert a==(m and d<0) and z==(m and d>0),('partition physical address',x,xx,r,deg)
     counts[0 if not m else 1 if d<0 else 2]+=1
  assert min(counts)>25
  results.append({'x_center':x,'split_valid':True,'solid_volume_mm3':s.Volume(),'partition_volume_mm3':total,'normal_dot':normals,'witnesses':{'outside':counts[0],'negative_side_material':counts[1],'positive_side_material':counts[2]}})
 return {'step_sha256':sha(p),'requirements_sha256':REQHASH,'independent_splitter':True,'cuts':results,'manufacturing_release_allowed':False}
if __name__=='__main__':
 result=run(ROOT/'SPURV-0248.step');(ROOT/'halfspace-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
