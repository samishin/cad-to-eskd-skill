import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
from OCP.TopoDS import TopoDS
from OCP.BRepLib import BRepLib
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='882b0fb68078f96058150cb066ceb2880f5b63d3db3dd77dc630f5cc7e6a400e'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual')
 return json.loads(raw)
def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def wire(p):return cq.Wire.makePolygon([V(*q)for q in p+[p[0]]])
def extrusion(p,h):return cq.Solid.extrudeLinear(wire(p),[],V(0,0,h))
def exact_bilinear(a,b):
 faces=[]
 k=TColStd_Array1OfReal(1,2);m=TColStd_Array1OfInteger(1,2)
 k.SetValue(1,0);k.SetValue(2,1);m.SetValue(1,2);m.SetValue(2,2)
 for i in range(4):
  j=(i+1)%4;ps=TColgp_Array2OfPnt(1,2,1,2)
  for u,v,p in [(1,1,a[i]),(2,1,a[j]),(1,2,b[i]),(2,2,b[j])]:ps.SetValue(u,v,gp_Pnt(*p))
  su=Geom_BSplineSurface(ps,k,k,m,m,1,1,False,False)
  f=cq.Face(BRepBuilderAPI_MakeFace(su,1e-8).Face());assert f.isValid();faces.append(f)
 faces += [cq.Face.makeFromWires(wire(p))for p in(a,b)]
 sew=BRepBuilderAPI_Sewing(1e-7)
 for f in faces:sew.Add(f.wrapped)
 sew.Perform();sh=cq.Shape.cast(sew.SewedShape());assert sh.isValid()and len(sh.Shells())==1
 so=BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(sh.Shells()[0].wrapped)).Solid();BRepLib.OrientClosedSolid_s(so);s=cq.Solid(so);assert s.isValid()and s.Volume()>0;return s
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=cyl(24,0,32).fuse(cyl(31,32,40)).clean()
 a=[(-10,-5),(6,-5),(6,5),(-10,5)]
 b=[(5.8,-10.6),(13,-1),(.2,8.6),(-7,-1)]
 if m=='wrong_lower_rect':a=[(-11,-5),(7,-5),(7,5),(-11,5)]
 if m=='wrong_upper_rect':b=[(x*1.1,y)for x,y in b]
 if m=='wrong_upper_phase':b=[(3+(y+1),-1-(x-3))for x,y in b]
 if m=='wrong_correspondence_one_corner':b=b[1:]+b[:1]
 def transf(p):
  if m=='mirror_twist_y':return [(x,-y)for x,y in p]
  if m=='rotate_bore_90':return [(-y,x)for x,y in p]
  if m=='rotate_bore_180':return [(-x,-y)for x,y in p]
  if m=='shift_bore_y':return [(x,y+2)for x,y in p]
  return p
 a,b=transf(a),transf(b)
 za=9 if m=='wrong_transition_level'else 8;zb=28
 lo=[(*p,za)for p in a];hi=[(*p,zb)for p in b]
 ch=extrusion([(*p,0)for p in a],za).fuse(exact_bilinear(lo,hi),extrusion(hi,40-zb)).clean()
 s=s.cut(ch).clean()
 if m!='missing_H':s=s.cut(cyl(3,0,40 if m=='H_full_through'else 6 if m=='wrong_H_depth'else 5,18 if m=='shift_H'else 17,0))
 if m!='missing_K':s=s.cut(cyl(2.5,34 if m=='wrong_K_depth'else 35,40,20 if m=='mirror_K_x'else -20,0))
 s=s.clean();assert s.isValid()and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),cut_projection(s,2,4,1,(1,0,0)),cut_projection(s,2,18,1,(1,0,0)),cut_projection(s,2,37,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0409.step')
