"""Original civilian educational skew planar windows, no functional channel or pressure claim."""
import cadquery as cq,json
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def block():return cq.Solid.makeBox(100,70,40)
def prism(rows,z0,z1):
 return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,z0) for x,y in rows],close=True),[],V(0,0,z1-z0)).clean()
def tools(mut=''):
 a=[(0,12),(100,22),(100,34),(0,24)]
 if mut=='A_shift':a=[(x,y+3) for x,y in a]
 if mut=='A_reverse':a=[(100-x,y) for x,y in a]
 if mut=='A_straight':a=[(0,17),(100,17),(100,29),(0,29)]
 if mut=='A_width':a[2]=(100,33)
 b=[(63,0),(80,0),(73,70),(52.5,70)]
 if mut=='B_reverse':b=[(x,70-y) for x,y in b]
 if mut=='B_shift':b=[(x-4,y) for x,y in b]
 if mut=='B_parallel':b=[(62.125,0),(80.875,0),(72.125,70),(53.375,70)]
 if mut=='B_taper':b[3]=(53.5,70)
 return dict(A=prism(a,5,12 if mut!='A_communicate' else 28),B=prism(b,26,34),C=cq.Solid.makeCylinder(5,6 if mut!='C_depth' else 7,V(25 if mut=='C_shift' else 20,45,33 if mut=='C_depth' else 34)) if mut!='C_breakthrough' else cq.Solid.makeCylinder(5,40,V(20,45,0)))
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
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),L=hlr(s,(-1,0,0),(0,-1,0)),A=cut_projection(s,2,8.5,1,(1,0,0)),B=cut_projection(s,2,30,1,(1,0,0)),V=cut_projection(s,0,66,-1,(0,-1,0)),G=cut_projection(s,0,20,-1,(0,-1,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0381.step')
