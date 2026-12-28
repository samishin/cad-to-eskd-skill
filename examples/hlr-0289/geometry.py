from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',ROOT.parents[1]/'recovery/preview26-corrected218/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def params(mut=None):
 return [(25+(mut=='A_shift'),105+(mut=='A_shift')+(mut=='A_span'),18+.5*(mut=='A_z'),6+.5*(mut=='A_mouth'),10+.5*(mut=='A_root'),5+.5*(mut=='A_depth')),
         (190+(mut=='B_shift'),260+(mut=='B_shift')+(mut=='B_span'),39.5+.5*(mut=='B_z'),8+.5*(mut=='B_mouth'),12+.5*(mut=='B_root'),4+.5*(mut=='B_depth'))]
def tool(a,b,z,m,w,d,r,mirror=False):
 # Entire trapezoid sector revolved from actual meridional polygon; axial sloping profiles make true cones.
 # Extend into the bore by 0.5 mm along the two flank lines to avoid coincident inner cylindrical faces.
 lo=z-m/2;hi=z+m/2;dr=(w-m)/2
 if mirror:lo,hi=z-w/2,z+w/2;dr=(m-w)/2
 p=[(r-.5,lo+dr*.5/d),(r+d,lo-dr),(r+d,hi+dr),(r-.5,hi-dr*.5/d)]
 return cq.Workplane('XZ').polyline(p).close().revolve(b-a,(0,0),(0,1)).val().rotate(V(0,0,0),V(0,0,1),a)
def body(mut=None):
 h=60+.5*(mut=='height');r=22+.5*(mut=='bore');rf=44+.5*(mut=='flange');rb=38+.5*(mut=='body_d');hf=9+.5*(mut=='flange_h');flat=42+.5*(mut=='flat')
 base=cq.Solid.makeCylinder(rf,hf).cut(cq.Solid.makeBox(8,100,hf+2,V(flat,-50,-1)))
 s=base.fuse(cq.Solid.makeCylinder(rb,h-hf,V(0,0,hf))).cut(cq.Solid.makeCylinder(r,h+2,V(0,0,-1)))
 for i,row in enumerate(params(mut)):
  if mut=='missing_B' and i:continue
  if mut=='joined_B' and i:row=(105,260,*row[2:])
  s=s.cut(tool(*row,r,mirror=(mut=='A_reversed' and i==0))).clean()
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 f=hlr(s,(0,-1,0),(1,0,0));t=hlr(s,(0,0,1),(1,0,0))
 a=cut_projection(s,2,18,1,(1,0,0));b=cut_projection(s,2,39.5,1,(1,0,0))
 c=cut_projection(s.rotate(V(0,0,0),V(0,0,1),-100),1,0,-1,(1,0,0))
 d=cut_projection(s.rotate(V(0,0,0),V(0,0,1),-200),1,0,-1,(1,0,0))
 return f,t,a,b,c,d
if __name__=='__main__':model(ROOT/'SPURV-0289.step')
