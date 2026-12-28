"""Civil manual measuring-fixture adjustment pin, smooth symbolic thread zones."""
from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview25-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;X=V(1,0,0)
R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 L=100+(mut=='length');a=24+(mut=='left_shoulder');b=58+(mut=='right_shoulder')
 r1=12+.5*(mut=='left_d');r2=17+.5*(mut=='mid_d');r3=15+.5*(mut=='right_d')
 k1=1+.4*(mut=='left_chamfer');k2=2+.4*(mut=='right_chamfer');k3=1+.3*(mut=='mouth_chamfer')
 s=cq.Solid.makeCone(r1-k1,r1,k1,V(0,0,0),X).fuse(cq.Solid.makeCylinder(r1,a-k1,V(k1,0,0),X))
 s=s.fuse(cq.Solid.makeCylinder(r2,b-a,V(a,0,0),X)).fuse(cq.Solid.makeCylinder(r3,L-b-k2,V(b,0,0),X)).fuse(cq.Solid.makeCone(r3,r3-k2,k2,V(L-k2,0,0),X)).clean()
 # Two distinct flat surfaces only in the middle station interval.
 h=13+.5*(mut=='flat_gap');off=.5*(mut=='flat_offset')
 s=s.cut(cq.Solid.makeBox(b-a,50,25,V(a,-25,h+off)))
 if mut!='one_flat':s=s.cut(cq.Solid.makeBox(b-a,50,25,V(a,-25,-h+off-25)))
 dep=28+(mut=='socket_depth');r=5.25+.25*(mut=='socket_d');y=.5*(mut=='socket_offset')
 if mut=='through':dep=L+1
 s=s.cut(cq.Solid.makeCylinder(r,dep-k3,V(L-dep,y,0),X)).cut(cq.Solid.makeCone(r,r+k3,k3,V(L-k3,y,0),X))
 if mut=='conical_floor':s=s.cut(cq.Solid.makeCone(0,r,3,V(L-dep-3,y,0),X))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,40,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0260.step')
