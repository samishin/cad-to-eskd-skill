from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def profile(n,phase,offset,rads):
 return [(r*math.cos(math.radians(phase+360*j/n+a)),r*math.sin(math.radians(phase+360*j/n+a))) for j in range(n) for a,r in zip(offset,rads)]
def prism(poly,z,h):return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,z) for x,y in poly+[poly[0]]]),[],V(0,0,h))
def make_model(path,mut=None):
 rad=44+(mut=='outer');flat=39+(mut=='flat');L=56+(mut=='length');a=20+(mut=='A_station');b=30+(mut=='B_station');rr=26+(mut=='relief_radius')
 s=cq.Solid.makeCylinder(rad,L).cut(cq.Solid.makeBox(20,100,L+2,V(flat,-50,-1)))
 n1=6+(mut=='A_count');n2=8+(mut=='B_count');p1=5+(mut=='A_phase');p2=22+(mut=='B_phase')
 if mut=='same_phase':p2=p1
 if mut=='swap_phase':p1,p2=p2,p1
 A=profile(n1,p1,(-14,-7,7,14),(23,18+(mut=='A_inner'),18+(mut=='A_inner'),23))
 B=profile(n2,p2,(-12,0,12),(24,17.5+(mut=='B_inner'),24))
 if mut=='same_form':B=profile(n2,p2,(-12,-5,5,12),(24,17.5,17.5,24))
 if mut=='swap_belts':A,B=B,A
 if mut=='B_width':B=profile(n2,p2,(-13,0,13),(24,17.5,24))
 if mut=='A_width':A=profile(n1,p1,(-15,-7,7,15),(23,18,18,23))
 s=s.cut(prism(A,-1,a+1)).cut(cq.Solid.makeCylinder(rr,b-a,V(0,0,a))).cut(prism(B,b,L-b+1)).clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path))
def views(s):return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,10,1,(1,0,0)),cut_projection(s,2,43,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0305.step')
