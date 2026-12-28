"""Civil inspection-table stop. New revision, exact BRep only."""
from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview25-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file())
sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 L=112+(mut=='overall');lab=74+(mut=='base_length');W=38+(mut=='width');H=26+(mut=='height')
 w=20+(mut=='tang_width');h=14+(mut=='tang_height');y=6+(mut=='tang_y');z=9+(mut=='tang_z')
 s=cq.Solid.makeBox(lab,W,H).fuse(cq.Solid.makeBox(L-lab,w,h,V(lab,y,z))).clean()
 c1=22+(mut=='hole1_x');c2=54+(mut=='hole2_x');yy=19+(mut=='holes_y')
 r1=5+.5*(mut=='hole1_d');r2=4+.5*(mut=='hole2_d');r3=8+.5*(mut=='counter_d');dep=5+(mut=='counter_depth')
 s=s.cut(cq.Solid.makeCylinder(r1,H+2,V(c1,yy,-1))).cut(cq.Solid.makeCylinder(r2,H+2,V(c2,yy,-1)))
 if mut!='no_counter':
  s=s.cut(cq.Solid.makeCylinder(r3,dep+1,V(c2,yy,H-dep if mut!='reverse_counter' else -1)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,19,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0251.step')
