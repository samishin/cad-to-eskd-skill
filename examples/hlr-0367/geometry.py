"""One fixed civil educational stepped body, actual analytic cylinders."""
import math,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
# address, start, end, diameter, direction
CY=[('P1',(0,22,13),110,12,(1,0,0)),('P1L',(0,22,13),10,20,(1,0,0)),('P1R',(103,22,13),7,16,(1,0,0)),
('P2',(84,0,41),80,10,(0,1,0)),('P2F',(84,0,41),11,18,(0,1,0)),('P2R',(84,71,41),9,14,(0,1,0)),
('P3',(84,55,24),28,9,(0,0,1)),('P4',(34,58,23),9,8,(0,0,1)),('P4T',(34,58,28),4,14,(0,0,1))]
def outer(mut=''):
 pts=[(0,0),(110,0),(110,45 if mut=='slope' else 46),(96,52),(62,52),(62,32),(0,32)]
 w=cq.Wire.makePolygon([V(x,0,z) for x,z in pts],close=True)
 return cq.Solid.extrudeLinear(w,[],V(0,80,0))
def make_model(path,mut=''):
 s=outer(mut)
 for k,orig,L,D,d in CY:
  p=list(orig)
  if mut=='no_'+k:continue
  if mut==k+'_radius':D+=1
  if mut==k+'_depth':L-=1
  if mut=='P2_low' and k in ('P2','P2F','P2R'):p[2]=13
  if mut=='P1_reverse' and k in ('P1L','P1R'):p[0]=110-L-p[0]
  if mut=='P2_reverse' and k in ('P2F','P2R'):p[1]=80-L-p[1]
  if mut=='P3_open' and k=='P3':p[2]=0;L=52
  if mut=='P3_isolate' and k=='P3':p[0]=72
  if mut=='P4_shift' and k in ('P4','P4T'):p[0]=30
  if mut=='P4_mirror' and k in ('P4','P4T'):p[1]=60
  s=s.cut(cq.Solid.makeCylinder(D/2,L,V(*p),V(*d)))
  if mut=='P3_cone' and k=='P3':s=s.cut(cq.Solid.makeCone(0,D/2,2,V(p[0],p[1],22)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),L=hlr(s,(-1,0,0),(0,-1,0)),A=cut_projection(s,1,22,1,(-1,0,0)),B=cut_projection(s,0,84,1,(0,1,0)),C=cut_projection(s,1,58,1,(-1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0367.step')
