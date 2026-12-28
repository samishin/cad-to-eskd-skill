"""Civil block with opposing chambers and a sole true oblique internal connection."""
from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview25-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 L=108+(mut=='length');W=72+(mut=='width');H=32+(mut=='height')
 a=28+(mut=='round_x');y=36+(mut=='round_y');r=15+.5*(mut=='round_d');depth=16+(mut=='round_depth')
 x=64+(mut=='rect_x');yy=24+(mut=='rect_y');lx=30+(mut=='rect_length');wy=24+(mut=='rect_width');dep=14+(mut=='rect_depth')
 s=cq.Solid.makeBox(L,W,H)
 c=cq.Solid.makeCylinder(r,depth+1,V(a,y,H-depth))
 rect=cq.Solid.makeBox(lx,wy,dep+1,V(x,yy,-1))
 # Start/end disks are wholly inside the prescribed communicating chambers.
 angle=math.radians(15+2*(mut=='angle'));ux=math.cos(angle);uz=-math.sin(angle);radius=4+.5*(mut=='channel_d')
 start=V(28,36+(mut=='channel_y'),24+(mut=='channel_z'));distance=56/ux
 if mut=='third_mouth':start=V(-1,36,24+29*math.tan(angle));distance=85/ux
 s=s.cut(c).cut(rect)
 if mut!='no_channel':s=s.cut(cq.Solid.makeCylinder(radius,distance,start,V(ux,0,uz)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,36,-1,(1,0,0)),cut_projection(s,0,52,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0256.step')
