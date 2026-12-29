"""Original civilian decorative educational plate, exact OCP Bezier analytic geometry."""
import cadquery as cq, math,json
from pathlib import Path
from OCP.Geom import Geom_BezierCurve
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def bezier(pts):
 a=TColgp_Array1OfPnt(1,3)
 for i,p in enumerate(pts,1):a.SetValue(i,gp_Pnt(*p,0))
 return cq.Edge(BRepBuilderAPI_MakeEdge(Geom_BezierCurve(a)).Edge())
def extr(w):return cq.Solid.extrudeLinear(w,[],V(0,0,8))
def tools(mut=''):
 n=cq.Solid.makeBox(10,10,8,V(0,31 if mut=='notch_shift' else 30,0) if mut!='notch_closed' else V(2,30,0))
 top=[(20,40),(35,52),(50,40)];bot=[(50,40),(35,32),(20,40)]
 if mut=='lens_mirror':top[1]=(35,48);bot[1]=(35,28)
 if mut=='lens_shift':top=[(x+2,y) for x,y in top];bot=[(x+2,y) for x,y in bot]
 if mut=='lens_facet':w=cq.Wire.makePolygon([V(20,40,0),V(35,46,0),V(50,40,0),V(35,36,0)],close=True)
 else:w=cq.Wire.assembleEdges([bezier(top),bezier(bot)])
 l=extr(w)
 th=math.radians(-30 if mut=='ellipse_sign' else 30)
 e=cq.Edge.makeEllipse(10 if mut!='ellipse_axes' else 11,6 if mut!='ellipse_axes' else 60/11,V(85,25,0),V(0,0,1),V(math.cos(th),math.sin(th),0))
 ell=extr(cq.Wire.assembleEdges([e]))
 c=cq.Solid.makeCylinder(7 if mut!='circle_radius' else 6.8,8,V(82+ (2 if mut=='circle_shift' else 0),60,0))
 return dict(N=n,L=l,E=ell,R=c)
def make_model(path,mut=''):
 s=cq.Solid.makeBox(120,80,8 if mut!='thickness' else 9)
 for n,t in tools(mut).items():
  if mut!='no_'+n:s=s.cut(t)
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 a=cut_projection(s,1,40,-1,(1,0,0))
 q=s.translate(V(-85,-25,0)).rotate(V(0,0,0),V(0,0,1),-30)
 b=cut_projection(q,1,0,-1,(1,0,0))
 return dict(T=hlr(s,(0,0,1),(1,0,0)),F=hlr(s,(0,-1,0),(1,0,0)),A=a,B=b)
if __name__=='__main__':make_model(ROOT/'SPURV-0379.step')
def cut_hatch(g,s):
 # Actual section operation includes the pre-existing coplanar notch wall edges.
 # Select exactly the closed interior-cut loops by boundary x10 divider.
 seg=[r for r in g['section'] if min(x for x,z in r)>=10-1e-6]
 return closed_loops(seg)
