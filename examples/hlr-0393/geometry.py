"""Original civilian nonfunctional monolith: two orthogonal integral cylindrical bosses with independent true oblique planes."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def block():return cq.Solid.makeBox(60,50,20)
def tool_T(mut=''):
 k=-.2 if mut=='T_reverse' else 0 if mut=='T_flat' else .2
 center=33 if mut=='T_height' else 32
 cap=lambda x:center+k*(x-18)
 w=cq.Wire.makePolygon([V(x,0,z) for x,z in [(0,20),(60,20),(60,cap(60)),(0,cap(0))]],close=True)
 t=cq.Solid.makeCylinder(9 if mut=='T_radius' else 10,30,V(20 if mut=='T_shift' else 18,18,20)).intersect(cq.Solid.extrudeLinear(w,[],V(0,50,0)))
 return t.clean()
def tool_S(mut=''):
 k=-.3 if mut=='S_reverse' else 0 if mut=='S_flat' else .3
 center=71 if mut=='S_height' else 70
 cap=lambda y:center+k*(y-35)
 w=cq.Wire.makePolygon([V(x,y,0) for x,y in [(60,10),(cap(10),10),(cap(50),50),(60,50)]],close=True)
 # y range 10..50 includes circular profile y28..42; small positive x extent for ±.3 slopes.
 s=cq.Solid.makeCylinder(6 if mut=='S_radius' else 7,30,V(60,37 if mut=='S_shift' else 35,10),V(1,0,0)).intersect(cq.Solid.extrudeLinear(w,[],V(0,0,20)))
 return s.clean()
def make_model(path,mut=''):
 s=block()
 if mut!='no_T':s=s.fuse(tool_T(mut))
 if mut!='no_S':s=s.fuse(tool_S(mut))
 if mut!='no_B':s=s.cut(cq.Solid.makeCylinder(3.9 if mut=='B_radius' else 4,7 if mut=='B_depth' else 20 if mut=='B_through' else 6,V(47 if mut=='B_shift' else 45,15,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),R=hlr(s,(1,0,0),(0,1,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,1,18,-1,(1,0,0)),B=cut_projection(s,2,10,1,(1,0,0)),V=cut_projection(s,1,15,-1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0393.step')
