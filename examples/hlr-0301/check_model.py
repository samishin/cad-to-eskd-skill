"""Independent actual BRep, two isolated cavities and three disjoint protrusions."""
import math,itertools,hashlib
import cadquery as cq,numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from geometry import ROOT,R,sha,read,V,N
REQ='24eb1e8c41cfbe001b40ae9786719de11a6e6d653398ffd3ce18dc964a30995b'
def near(x,y,t=.0004):return abs(x-y)<t
def classify(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);r=cl.State()
 assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def rr(x,z):
 q=abs(x-31)-16;w=abs(z-25)-10
 return math.hypot(max(q,0),max(w,0))+min(max(q,w),0)-5
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 s=read(path);base=cq.Solid.makeBox(120,80,50)
 cav=[(42*30-(4-math.pi)*25)*30,math.pi*16*13*30]
 boss=[math.pi*121*12,math.pi*121*10,math.pi*81*18]
 assert near(s.Volume(),120*80*50-sum(cav)+sum(boss),.02),'actual volume'
 vs=sorted(base.cut(s).Solids(),key=lambda z:z.BoundingBox().xmin);bs=sorted(s.cut(base).Solids(),key=lambda z:z.Volume())
 assert len(vs)==2 and len(bs)==3 and all(z.isValid() for z in vs+bs),'independent open cavities / boss protrusions'
 for t,v,bnd in zip(vs,cav,[(10,52,0,30,10,40),(76,108,50,80,12,38)]):
  b=t.BoundingBox();assert near(t.Volume(),v,.01) and all(near(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),bnd))
 assert all(near(t.Volume(),v) for t,v in zip(bs,sorted(boss)))
 # Four true corner cylinders; three boss cylinders with known centers/axes.
 cyl=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  c=f._geomAdaptor().Cylinder();p=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
  cyl.append((c.Radius(),p.X(),p.Y(),p.Z(),d.X(),d.Y(),d.Z(),b.ymin,b.ymax,f.Area()))
 assert len(cyl)==7
 for x,z in itertools.product((15,47),(15,35)):
  assert sum(near(q[0],5) and near(q[1],x) and near(q[3],z) and abs(q[5])>.999999 and near(q[7],0) and near(q[8],30) for q in cyl)==1
 normals=[(0,0,1),(0,1,0),N];centers=[(30,55,50),(20,80,25),(120,22,22)]
 ends=[]
 for C,n,r,h in zip(centers,normals,[11,11,9],[12,10,18]):
  c=np.array(C);d=np.array(n);end=c+h*d
  matches=[z for z in cyl if near(z[0],r) and abs(abs(np.dot(z[4:7],d))-1)<1e-7 and np.linalg.norm(np.cross(np.array(z[1:4])-c,d))<1e-6]
  assert len(matches)==1,('true boss axis',C)
  fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near(f.Area(),math.pi*r*r) and np.linalg.norm(np.array(f.Center().toTuple())-end)<1e-5 and abs(np.dot(f.normalAt().toTuple(),d)-1)<1e-7]
  assert len(fs)==1,('true independent boss end',C,end)
  ends.append({'base_center_mm':C,'end_center_mm':end.tolist(),'normal':n,'diameter_mm':2*r,'actual_plane_area_mm2':fs[0].Area(),'protrusion_mm':h})
 # True ellipse at rear floor and at several actual internal normal sections.
 ell=[]
 for e in s.Edges():
  if e.geomType()!='ELLIPSE':continue
  v=e._geomAdaptor().Ellipse();p=v.Location()
  if near(v.MajorRadius(),16) and near(v.MinorRadius(),13) and near(p.X(),92) and near(p.Y(),50) and near(p.Z(),25):ell.append(('floor',50))
 assert len(ell)==1,'real ellipse floor'
 ex=[f for f in s.Faces() if f.geomType()=='EXTRUSION'];assert len(ex)==1
 surf=ex[0]._geomAdaptor();curve=surf.BasisCurve();bp=curve.Location();d=surf.Direction()
 assert type(curve).__name__=='Geom_Ellipse' and near(curve.MajorRadius(),16) and near(curve.MinorRadius(),13) and near(bp.X(),92) and near(bp.Z(),25) and abs(d.Y())>.999999,'actual analytic elliptic extrusion basis'
 # Physical void complement's side opening and exact sectional area. Intersect
 # the imported void at Y stations, use true ellipse edge/area.
 for y in (50.5,65,79.5):
  op=BRepAlgoAPI_Section(vs[1].wrapped,gp_Pln(gp_Pnt(0,y,0),gp_Dir(0,1,0)),False);op.Build();assert op.IsDone()
  es=cq.Shape.cast(op.Shape()).Edges();w=cq.Wire.assembleEdges(es);assert w.IsClosed()
  area=cq.Face.makeFromWires(w).Area();assert near(area,math.pi*16*13,.04),('section approximation area',y,area)
  errors=[abs(((p.x-92)/16)**2+((p.z-25)/13)**2-1) for e in es for p in (e.positionAt(i/72) for i in range(73))]
  assert max(errors)<2e-5,'actual section ellipse locus'
  ell.append((y,area,max(errors)))
 # Independently signed cavity classifiers and protrusion classification.
 cls=[BRepClass3d_SolidClassifier(q.wrapped) for q in [s,*vs]];counts=[0,0,0]
 for x,y,z in itertools.product(np.arange(2.3,120,10.1),np.arange(3.7,80,10.4),np.arange(3.9,50,8.8)):
  q1=max(rr(x,z),y-30)
  q2=max((math.hypot((x-92)/16,(z-25)/13)-1)*13,50-y)
  if min(abs(q1),abs(q2))<.2:continue
  n=1 if q1<0 else 2 if q2<0 else 0
  assert classify(cls[0],(x,y,z))==(n==0),('internal membership',x,y,z);counts[n]+=1
  if n:assert classify(cls[n],(x,y,z))
 assert min(counts)>15
 for y in (50.5,65.,79.5):
  for deg in range(0,360,45):
   th=math.radians(deg)
   for rad in (.95,1.05):
    p=(92+16*rad*math.cos(th),y,25+13*rad*math.sin(th))
    assert classify(cls[0],p)==(rad>1),'actual ellipse boundary membership'
    assert classify(cls[2],p)==(rad<1);counts[2 if rad<1 else 0]+=1
 pcount=0
 for C,n,r,h in zip(centers,normals,[11,11,9],[12,10,18]):
  c=np.array(C,dtype=float);d=np.array(n,dtype=float);u=np.cross(d,[0,1,0])
  if np.linalg.norm(u)<.01:u=np.cross(d,[1,0,0])
  u/=np.linalg.norm(u);v=np.cross(d,u)
  for axial in (h*.5,h-.4,h+.4):
   for theta in np.arange(0,2*math.pi,math.pi/4):
    for rad in (r-.4,r+.4):
     point=c+axial*d+rad*(u*math.cos(theta)+v*math.sin(theta))
     assert classify(cls[0],point)==(axial<h and rad<r),('actual boss material',point);pcount+=1
 return s,{'step_sha256':sha(path),'actual_volume_mm3':s.Volume(),'actual_disconnected_cavities_mm3':[t.Volume() for t in vs],'actual_disconnected_bosses_mm3':[t.Volume() for t in bs],'true_boss_end_planes':ends,'actual_ellipse_sections':ell,'cavity_membership_probes':counts,'boss_membership_probes':pcount,'manufacturing_release_allowed':False}
