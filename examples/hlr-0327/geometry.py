"""One real civil stepped polyhedron; analytical planar faces, no loft approximation."""
from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview29-integration-check/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def data(x,right,mut=None):
 W=40+(.12+.02*(mut=='W_slope'))*x+(4+1*(mut=='step_height')-4*(mut=='no_step'))*right
 H=28+(.06+.01*(mut=='H_slope'))*x+.5*(mut=='H_jump' and right)
 S=60+(.16-.02*(mut=='S_slope'))*x+.5*(mut=='S_jump' and right)
 if mut=='symmetry':W=H
 return W,H,S
def polygon(x,right,mut=None):
 W,H,S=data(x,right,mut)
 return [V(x,y,z) for y,z in ((0,0),(W,0),(W,S-W),(S-H,H),(0,H))]
def face(pts):return cq.Face.makeFromWires(cq.Wire.makePolygon(pts,close=True))
def prismatoid(x0,x1,right,mut=None):
 a,b=polygon(x0,right,mut),polygon(x1,right,mut)
 fs=[face(list(reversed(a))),face(b)]
 for i in range(len(a)):
  j=(i+1)%len(a);fs.append(face([a[i],a[j],b[j],b[i]]))
 shell=cq.Shell.makeShell(fs);s=cq.Solid.makeSolid(shell)
 assert s.isValid() and len(s.Solids())==1
 return s
def body(mut=None):
 x0=50+2*(mut=='step_station');x1=100+1*(mut=='length')
 # For symmetry mutation create a valid but different reflected body rather than
 # altering support-law ordering (which can collapse the pentagon).
 m=None if mut=='symmetry' else mut
 s=prismatoid(0,x0,False,m).fuse(prismatoid(x0,x1,True,m)).clean()
 if mut=='symmetry':s=s.rotate(V(0,0,0),V(1,0,0),180).translate(V(0,56,34))
 if mut=='mirror_x':s=s.mirror('YZ').translate(V(100,0,0))
 if mut=='wrong_sign':s=s.mirror('XZ').translate(V(0,56,0))
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,20,1,(0,1,0)),cut_projection(s,0,45,1,(0,1,0)),cut_projection(s,0,80,1,(0,1,0)),cut_projection(s,2,10,1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0327.step')
