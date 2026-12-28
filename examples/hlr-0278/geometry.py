from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def frame(theta,r0=24,pitch=12,orient=1):
 a=pitch/(2*math.pi);r=r0+a*theta
 c=V(r*math.cos(theta),orient*r*math.sin(theta),0)
 tv=V(a*math.cos(theta)-r*math.sin(theta),orient*(a*math.sin(theta)+r*math.cos(theta)),0).normalized()
 nv=V(-tv.y,tv.x,0)
 return c,tv,nv
def curve_spec(mut=None):
 return {'r0':25 if mut=='r0' else 24,'pitch':11 if mut=='pitch' else 2 if mut=='overlap' else 12,'end':math.radians(780 if mut=='turn_count' else 810),'orient':-1 if mut=='mirror' else 1,'width':2.8 if mut=='width' else 2.4,'height':9 if mut=='height' else 8,'inner':58 if mut=='swap_ends' else 13 if mut=='inner_length' else 12,'outer':12 if mut=='swap_ends' else 57 if mut=='outer_length' else 58}
def model(path,mut=None):
 z=curve_spec(mut);theta=z['end'];w=z['width'];kw={k:z[k] for k in ('r0','pitch','orient')}
 c0,t0,n0=frame(0,**kw);c1,t1,n1=frame(theta,**kw)
 if mut=='nontangent_inner':t0=V(0,z['orient'],0)
 if mut=='nontangent_outer':t1=V(-1,0,0)
 sides=[]
 for sign in (1,-1):
  ps=[];tangs=[];parameters=[]
  def offset(u):
   c,t,n=frame(u,**kw);d=sign*(w/2 + (.18*math.sin(u) if mut=='variable_width' else 0))
   return c+n*d
  for i in range(181):
   u=theta*i/180;parameters.append(u);ps.append(offset(u));h=1e-5
   # derivative at actual θ, avoids chord-length endpoint tangent scaling pathology
   tangs.append((offset(u+h)-offset(u-h))*(.5/h))
  e=cq.Edge.makeSpline(ps,tangents=tangs,parameters=parameters,scale=False)
  a=ps[0]-t0*z['inner'];b=ps[-1]+t1*z['outer']
  sides.append((a,ps[0],ps[-1],b,e))
 l,r=sides
 eds=[cq.Edge.makeLine(l[0],l[1]),l[4],cq.Edge.makeLine(l[2],l[3]),cq.Edge.makeLine(l[3],r[3]),cq.Edge.makeLine(r[3],r[2]),r[4],cq.Edge.makeLine(r[1],r[0]),cq.Edge.makeLine(r[0],l[0])]
 wire=cq.Wire.assembleEdges(eds);assert wire.IsClosed()
 face=cq.Face.makeFromWires(wire);assert face.isValid(),('invalid planar strip',mut)
 s=cq.Solid.extrudeLinear(wire,[],V(0,0,z['height']));assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 xs=cq.importers.importStep(str(path)).vals();assert len(xs)==1 and xs[0].isValid() and len(xs[0].Solids())==1
 return xs[0].Solids()[0]
def section_data(s):
 from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
 from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
 c,t,n=frame(math.radians(810));p=c+t*50
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*p.toTuple()),gp_Dir(*t.toTuple())),False);op.Build();assert op.IsDone()
 from section_geometry import sample
 # Section x axis = n, y=+Z; actual plane normal t (t cross n = +Z)
 lines=[[(float((q-p).dot(n)),float(q.z)) for q in sample(e)] for e in cq.Shape.cast(op.Shape()).Edges()]
 return {'section':lines,'point':p.toTuple(),'direction':t.toTuple(),'normal_in_plane':n.toTuple()}
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),section_data(s)
if __name__=='__main__':model(ROOT/'SPURV-0278.step')
