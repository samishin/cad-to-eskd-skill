"""Original civilian nonfunctional instrument cover. True circle and degree-2 Bezier."""
import math,json
from pathlib import Path
import cadquery as cq
from OCP.Geom import Geom_BezierCurve
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def f(x):
 return 30+math.sqrt(max(0,400-(x-20)**2)) if x<20 else 50 if x<=90 else 50-(x-90)**2/90
def v(x,z,y=0):return V(x,y,z)
def bezier(points,y=0):
 arr=TColgp_Array1OfPnt(1,3)
 for i,(x,z) in enumerate(points,1):arr.SetValue(i,gp_Pnt(x,y,z))
 return cq.Edge(BRepBuilderAPI_MakeEdge(Geom_BezierCurve(arr)).Edge())
def profile(x0,x1,y,zoffset,zbottom,mut=None):
 z=lambda x:f(x)+zoffset
 p0=v(x0,z(x0),y);p1=v(20,50+zoffset,y);p2=v(90,50+zoffset,y);p3=v(x1,z(x1),y)
 if mut=='left_arc_wrong':
  m=v((x0+20)/2,(z(x0)+z(20))/2+2,y)
 else:
  angle=(math.acos((x0-20)/20)+math.pi/2)/2;m=v(20+20*math.cos(angle),30+zoffset+20*math.sin(angle),y)
 e0=cq.Edge.makeThreePointArc(p0,m,p1)
 e1=cq.Edge.makeLine(p1,p2)
 if mut=='right_circle':
  e2=cq.Edge.makeThreePointArc(p2,v((90+x1)/2,z((90+x1)/2),y),p3)
 else:
  pz=50+zoffset+(1 if mut=='right_control' else 0);e2=bezier([(90,50+zoffset),((90+x1)/2,pz),(x1,z(x1))],y)
 es=[e0,e1,e2,cq.Edge.makeLine(p3,v(x1,zbottom,y)),cq.Edge.makeLine(v(x1,zbottom,y),v(x0,zbottom,y)),cq.Edge.makeLine(v(x0,zbottom,y),p0)]
 return cq.Wire.assembleEdges(es)
def rounded_window(x0,y0,x1,y1,r,z=45.99):
 pts=[(x0+r,y0),(x1-r,y0),(x1,y0+r),(x1,y1-r),(x1-r,y1),(x0+r,y1),(x0,y1-r),(x0,y0+r)]
 cs=[(x1-r,y0+r),(x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r)]
 es=[]
 for i in range(8):
  a,b=pts[i],pts[(i+1)%8]
  if i%2==0:es.append(cq.Edge.makeLine(V(*a,z),V(*b,z)))
  else:
   c=cs[i//2];dx=(a[0]+b[0])/2-c[0];dy=(a[1]+b[1])/2-c[1];m=math.hypot(dx,dy)
   es.append(cq.Edge.makeThreePointArc(V(*a,z),V(c[0]+r*dx/m,c[1]+r*dy/m,z),V(*b,z)))
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(es),[],V(0,0,5))
def make_model(path,mut=None):
 outer=cq.Solid.extrudeLinear(profile(0,120,0,0,0,mut if mut in ('left_arc_wrong','right_circle','right_control') else None),[],V(0,80,0))
 cavity=cq.Solid.extrudeLinear(profile(4,116,4+(.4 if mut=='cavity_shift' else 0),-3.5 if mut=='vertical_wrong' else -4,-.2,mut if mut in ('left_arc_wrong','right_circle','right_control') else None),[],V(0,72,0))
 s=outer.cut(cavity)
 dx=2 if mut=='P1_shift' else 0
 if mut=='P1_square':window=cq.Solid.makeBox(20,12,5,V(35,20,45.99))
 else:window=rounded_window(35+dx,20,55+dx,32,3)
 s=s.cut(window)
 hole=cq.Solid.makeCylinder(5,4.4,V(72+(2 if mut=='P2_shift' else 0),-.2,25),V(0,1,0));s=s.cut(hole)
 zp=44 if mut=='P3_open' else 46.5 if mut=='P3_wrong_floor' else 46
 py=50 if mut=='P3_shift' else 48;s=s.cut(cq.Solid.makeBox(8,12,60-zp,V(100,py,zp))).clean()
 assert s.isValid() and len(s.Solids())==1,'actual solid'
 cq.exporters.export(s,str(path));return s
def read_model(path):
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1;return s.Solids()[0]
def full_cut(s,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));lo=[-10.,-10.,-10.];hi=[130.,90.,60.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 box=cq.Solid.makeBox(*(hi[k]-lo[k] for k in range(3)),V(*lo))
 r=s.intersect(box).clean()
 return hlr(r,normal,xdir),cut_projection(s,axis,coord,observer,xdir)
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),full_cut(s,1,26,-1,(1,0,0)),full_cut(s,0,72,1,(0,1,0)),full_cut(s,1,54,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0361.step')
