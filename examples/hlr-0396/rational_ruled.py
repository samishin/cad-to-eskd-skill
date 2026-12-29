import cadquery as cq
from OCP.Geom import Geom_Circle,Geom_BSplineSurface
from OCP.GeomConvert import GeomConvert
from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array2OfReal,TColStd_Array1OfReal,TColStd_Array1OfInteger
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
from OCP.TopoDS import TopoDS
from OCP.BRepLib import BRepLib
from OCP.BRepAdaptor import BRepAdaptor_Surface
V=cq.Vector
def exact_ruled(a,b):
 cs=[GeomConvert.CurveToBSplineCurve_s(Geom_Circle(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1),gp_Dir(1,0,0)),r))for z,x,y,r in(a,b)]
 c=cs[0];n=c.NbPoles();k=c.NbKnots();ps=TColgp_Array2OfPnt(1,n,1,2);ws=TColStd_Array2OfReal(1,n,1,2)
 for j,cc in enumerate(cs,1):
  assert cc.NbPoles()==n and cc.NbKnots()==k and cc.IsRational()
  for i in range(1,n+1):ps.SetValue(i,j,cc.Pole(i));ws.SetValue(i,j,cc.Weight(i))
 uk=TColStd_Array1OfReal(1,k);um=TColStd_Array1OfInteger(1,k);vk=TColStd_Array1OfReal(1,2);vm=TColStd_Array1OfInteger(1,2)
 for i in range(1,k+1):uk.SetValue(i,c.Knot(i));um.SetValue(i,c.Multiplicity(i))
 vk.SetValue(1,0);vk.SetValue(2,1);vm.SetValue(1,2);vm.SetValue(2,2)
 su=Geom_BSplineSurface(ps,ws,uk,vk,um,vm,c.Degree(),1,c.IsPeriodic(),False)
 side=cq.Face(BRepBuilderAPI_MakeFace(su,1e-8).Face());assert side.isValid()
 caps=[]
 for t in (a,b):
  ee=[e for e in side.Edges()if abs(e.BoundingBox().zmin-t[0])<1e-5 and abs(e.BoundingBox().zmax-t[0])<1e-5]
  assert ee
  w=cq.Wire.assembleEdges(ee);caps.append(cq.Face.makeFromWires(w))
 sew=BRepBuilderAPI_Sewing(1e-7)
 for f in [side,*caps]:sew.Add(f.wrapped)
 sew.Perform();sh=cq.Shape.cast(sew.SewedShape());assert sh.isValid() and len(sh.Shells())==1
 sol=BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(sh.Shells()[0].wrapped)).Solid();BRepLib.OrientClosedSolid_s(sol);s=cq.Solid(sol);assert s.isValid() and s.Volume()>0;return s
