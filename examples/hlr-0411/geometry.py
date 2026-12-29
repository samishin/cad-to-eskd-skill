"""Nonfunctional civilian spherical exterior exhibit housing; true revolved ellipse."""
import cadquery as cq,json
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def gross(mut=''):
 s=cq.Solid.makeSphere(30,V(0,0,24),V(0,0,1),-90,0,360).intersect(box(-40,40,-40,40,0,24)).clean()
 if mut=='no_flat':return s
 if mut=='flat_mirror':return s.intersect(box(-40,24,-40,40,0,24)).clean()
 return s.intersect(box(-18 if mut=='flat_breach' else -24,40,-40,40,0,24)).clean()
def ellipse_recess(x,y,z,er,ez):
 a=cq.Edge.makeEllipse(er,ez,V(x,y,z),V(0,-1,0),V(1,0,0),270,360)
 p=a.startPoint();q=a.endPoint();c=V(x,y,z)
 w=cq.Wire.assembleEdges([a,cq.Edge.makeLine(q,c),cq.Edge.makeLine(c,p)])
 return cq.Solid.revolve(w,[],360,V(x,y,z-30),V(x,y,z)).clean()
def make_model(path,mut=''):
 s=gross(mut)
 x,y,z=((-3,0,24) if mut=='mirror' else (0,3,24) if mut=='shift_y' else (3,0,22) if mut=='shift_z' else (3,0,24))
 er,ez=(18,22) if mut=='swap_axes' else (22,17) if mut=='wrong_polar' else (22,18)
 if mut=='sphere_recess':c=cq.Solid.makeSphere((22**2*18)**(1/3),V(x,y,z),V(0,0,1),-90,0,360)
 elif mut=='flat_recess':c=cq.Solid.makeCylinder(22,12,V(x,y,z-12))
 else:c=ellipse_recess(x,y,z,er,ez)
 s=s.cut(c)
 xx=-27 if mut=='rim_mirror' else 24 if mut=='rim_breach' else 27
 if mut!='no_rim':
  depth=24 if mut=='rim_through' else 5 if mut=='rim_depth' else 4
  s=s.cut(cq.Solid.makeCylinder(1.5,depth,V(xx,0,24-depth)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),L=hlr(s,(-1,0,0),(0,-1,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,1,0,-1,(1,0,0)),B=cut_projection(s,0,3,1,(0,1,0)),C=cut_projection(s,2,8,-1,(1,0,0)),G=cut_projection(s,2,22,1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0411.step')
