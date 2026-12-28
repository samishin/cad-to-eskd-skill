"""One educational channel, actual circle↔rounded rectangle transitions on nonparallel axes."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln,gp_Ax2
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import closed_loops
from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())

def sample(edge):
 if edge.geomType()=='LINE':return [edge.startPoint(),edge.endPoint()]
 length=edge.Length()
 if length<1e-7:return [edge.startPoint(),edge.endPoint()]
 a=edge._geomAdaptor();lo,hi=a.FirstParameter(),a.LastParameter()
 n=max(48,math.ceil(length/.16));assert n<10000
 # Parameter sampling, not arclength: OCCT's HLR may yield extremely short
 # spline segments where GCPnts_AbscissaPoint raises ConstructionError.
 q=[V(a.Value(lo+(hi-lo)*i/n)) for i in range(n+1)]
 return q
def hlr(solid,normal,xdir):
 algo=HLRBRep_Algo();algo.Add(solid.wrapped)
 algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(*normal),gp_Dir(*xdir))))
 algo.Update();algo.Hide();result=HLRBRep_HLRToShape(algo);out={}
 for label,method in [('sharp','VCompound'),('silhouette','OutLineVCompound')]:
  v=getattr(result,method)()
  out[label]=[] if v.IsNull() else [[(p.x,p.y) for p in sample(e)] for e in cq.Shape.cast(v).Edges() if e.Length()>1e-7]
 return out

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def wire(center,normal,u,shape):
 c=V(*center);n=V(*normal);u=V(*u);v=n.cross(u)
 if len(shape)==1:return cq.Wire.makeCircle(shape[0],c,n)
 w,h,r=shape
 pts=[c+u*x+v*y for x,y in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
 q=cq.Wire.makePolygon(pts+[pts[0]]);a=q.fillet2D(r,q.Vertices());assert a.isValid() and len(a.Edges())==8;return a
def path_profiles(inner=False,mut=None):
 z=1 if inner else 0
 c0=[9-z*2];c6=[10-z*2];rr=[24-z*4,18-z*4,5-z*2]
 m1=[22-z*4,18-z*4,7-z*2];m2=[22-z*4,19-z*4,7-z*2]
 if mut=='first_diam' and not inner:c0[0]+=.5
 if mut=='last_diam' and not inner:c6[0]+=.5
 if mut=='central_width' and not inner:rr[0]+=1
 if mut=='central_height' and not inner:rr[1]+=1
 if mut=='central_R' and not inner:rr[2]+=.5
 if mut=='first_mid_w' and not inner:m1[0]+=1
 if mut=='first_mid_h' and not inner:m1[1]+=1
 if mut=='first_mid_r' and not inner:m1[2]+=.5
 if mut=='second_mid_w' and not inner:m2[0]+=1
 if mut=='second_mid_h' and not inner:m2[1]+=1
 if mut=='second_mid_r' and not inner:m2[2]+=.5
 if mut=='inner_first' and inner:m1[0]-=.5
 if mut=='inner_second' and inner:m2[1]+=.5
 if mut=='inner_middle' and inner:rr[0]-=.5
 ax=(1,0,0);ay=(0,1,0);ux=(0,1,0);uy=(-1,0,0)
 def wx(x,shape):return wire((x,0,0),ax,ux,shape)
 def wy(y,shape):return wire((90,y,0),ay,uy,shape)
 X1=20;X2=55;Y1=50;Y2=85
 if mut=='first_station':X1+=1
 if mut=='second_station':Y1+=1
 # Use explicit geometric intermediate stations; smooth interpolating lofts
 # independently construct outer and inner. Surface continuity at seams is
 # not inferred from centerline tangency.
 w1=wx(X1,c0);w2=wx((X1+X2)/2,m1);w3=wx(X2,rr)
 w4=wy(Y1,rr);w5=wy((Y1+Y2)/2,m2);w6=wy(Y2,c6)
 p0=cq.Solid.makeCylinder(c0[0],X1,V(0,0,0),V(*ax))
 p1=cq.Solid.makeLoft([w1,w2,w3],False)
 p2=cq.Solid.revolve(w3,[],90,V(55,35,0),V(55,35,1))
 p3=cq.Solid.extrudeLinear(wire((90,35,0),ay,uy,rr),[],V(0,Y1-35,0))
 p4=cq.Solid.makeLoft([w4,w5,w6],False)
 p5=cq.Solid.makeCylinder(c6[0],105-Y2-(3 if inner and mut=='blocked_end' else 0),V(90,Y2,0),V(*ay))
 pieces=[p0,p1,p2,p3,p4,p5]
 out=pieces[0].fuse(*pieces[1:]).clean()
 assert out.isValid() and len(out.Solids())==1,('solid assembly',len(out.Solids()))
 return out
def model(path,mut=None):
 outer=path_profiles(False,mut);inner=path_profiles(True,mut)
 x=inner.cut(outer).Volume()
 assert abs(x)<1e-4,('inner outside outer',x)
 s=outer.cut(inner).clean();assert s.isValid() and len(s.Solids())==1
 if mut=='hidden_side_hole':s=s.cut(cq.Solid.makeCylinder(1,5,V(10,0,12),V(0,0,-1))).clean()
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1 and shapes[0].isValid() and len(shapes[0].Solids())==1
 return shapes[0].Solids()[0]
def stations():
 return [(V(37.5,0,0),V(1,0,0),V(0,1,0)),(V(90,42.5,0),V(0,1,0),V(-1,0,0)),(V(90,67.5,0),V(0,1,0),V(-1,0,0)),(V(10,0,0),V(1,0,0),V(0,1,0)),(V(90,95,0),V(0,1,0),V(-1,0,0))]
def normal_section(s,c,n,u):
 assert abs(n.dot(u))<1e-8
 v=n.cross(u);op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*c.toTuple()),gp_Dir(*n.toTuple())),False);op.Build();assert op.IsDone()
 es=cq.Shape.cast(op.Shape()).Edges()
 curves=[]
 for e in es:
  ps=[p-c for p in sample(e)]
  curves.append([(p.dot(u),p.dot(v)) for p in ps])
 loops=closed_loops(curves);assert len(loops)==2,('normal loops',len(loops))
 return {'center':c.toTuple(),'normal':n.toTuple(),'u':u.toTuple(),'section':curves,'actual_edges':es}
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),tuple(normal_section(s,*a) for a in stations())
if __name__=='__main__':model(ROOT/'SPURV-0307.step')
