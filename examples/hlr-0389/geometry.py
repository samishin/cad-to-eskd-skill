"""Original civilian nonfunctional educational block: spherical recess, independent elliptical blind pocket, open notch."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def block():return cq.Solid.makeBox(100,70,30)
def tools(mut=''):
 s=cq.Solid.makeSphere(9 if mut=='S_radius' else 10,V(32 if mut=='S_shift' else 30,25,31 if mut=='S_depth' else 32),angleDegrees1=-90,angleDegrees2=90)
 x=87 if mut=='E_depth' else 0 if mut=='E_through' else 88
 e=cq.Edge.makeEllipse(8,5,V(x,52 if mut=='E_shift' else 50,14),V(1,0,0),V(0,0,1) if mut=='E_rotate' else V(0,1,0))
 if mut=='E_round':e=cq.Edge.makeCircle(math.sqrt(40),V(x,50,14),V(1,0,0))
 ell=cq.Solid.extrudeLinear(cq.Wire.assembleEdges([e]),[],V(100-x,0,0))
 pts=[(0,50),(0,65),(12,58 if mut=='N_mirror' else 57)]
 if mut=='N_shift':pts=[(x,y-2) for x,y in pts]
 if mut=='N_closed':pts=[(x+2,y) for x,y in pts]
 n=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,0) for x,y in pts],close=True),[],V(0,0,30))
 return dict(S=s,E=ell,N=n)
def make_model(path,mut=''):
 s=block()
 for n,t in tools(mut).items():
  if mut!='no_'+n:s=s.cut(t)
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),R=hlr(s,(1,0,0),(0,1,0)),A=cut_projection(s,1,25,-1,(1,0,0)),B=cut_projection(s,0,94,1,(0,1,0)),V=cut_projection(s,2,14,1,(1,0,0)),G=cut_projection(s,1,57,-1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0389.step')
