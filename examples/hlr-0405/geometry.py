"""Civilian educational open bottom exhibit housing with corner window."""
import cadquery as cq,json
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def gross():return box(0,90,0,64,0,40)
def make_model(path,mut=''):
 s=gross().cut(box(7 if mut=='wall' else 6,84,6,58,0,34))
 if mut=='corner_mirror':s=s.cut(box(74,90,0,14,10,22))
 elif mut=='corner_single':s=s.cut(box(6,22,0,14,10,22))
 elif mut=='corner_split':s=s.cut(box(6,16,0,14,10,22)).cut(box(0,16,6,14,10,22))
 else:s=s.cut(box(0,16,0,14,0 if mut=='corner_low' else 28 if mut=='corner_high' else 10,12 if mut=='corner_low' else 40 if mut=='corner_high' else 22))
 y=31 if mut=='notch_shift' else 38
 s=s.cut(box(85 if mut=='notch_shallow' else 80,90,y,y+12,3 if mut=='notch_closed' else 0,18 if mut=='notch_closed' else 15))
 x=40 if mut=='roof_shift' else 44;h0,h1=(39,37) if mut=='slope_reverse' else (38,38) if mut=='flat' else (32,34) if mut=='breach' else (37,39)
 w=cq.Wire.makePolygon([V(x,22,h0),V(x+16,22,h1),V(x+16,22,40),V(x,22,40),V(x,22,h0)])
 s=s.cut(cq.Solid.extrudeLinear(w,[],V(0,14,0))).clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),L=hlr(s,(-1,0,0),(0,-1,0)),R=hlr(s,(1,0,0),(0,1,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,1,10,-1,(1,0,0)),B=cut_projection(s,0,10,-1,(0,-1,0)),C=cut_projection(s,1,44,1,(-1,0,0)),V=cut_projection(s,1,29,-1,(1,0,0)),G=cut_projection(s,2,16,1,(1,0,0)),E=cut_projection(s,2,8,-1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0405.step')
