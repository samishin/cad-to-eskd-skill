from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview28-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 L=100+.5*(mut=='base_l');W=66+.5*(mut=='base_w');h=24+.5*(mut=='base_h')
 a=30+(mut=='slot_shift_x');b=70+(mut=='slot_shift_x')+(mut=='slot_length');y=33+(mut=='slot_shift_y');r=10+.5*(mut=='slot_radius')
 floor=2 if mut=='blind_slot' else -1
 c=cq.Solid.makeBox(b-a,2*r,h-floor+1,V(a,y-r,floor)).fuse(cq.Solid.makeCylinder(r,h-floor+1,V(a,y,floor)),cq.Solid.makeCylinder(r,h-floor+1,V(b,y,floor))).clean()
 x=32+(mut=='step_shift');X=68+(mut=='step_shift')+(mut=='step_length');Y=49+(mut=='step_width');z=14+.5*(mut=='step_floor')
 if mut!='no_step':
  if mut=='mirror_step':q=cq.Solid.makeBox(X-x,Y-42,h-z+1,V(x,66-Y,z))
  else:q=cq.Solid.makeBox(X-x,Y-42,h-z+1,V(x,42,z))
  c=c.fuse(q).clean()
 if mut=='symmetric_step':c=c.fuse(cq.Solid.makeBox(X-x,Y-42,h-z+1,V(x,66-Y,z))).clean()
 if mut!='no_wedge':
  x=45+(mut=='wedge_shift');X=57+(mut=='wedge_shift')+(mut=='wedge_length');w=28+.5*(mut=='wedge_reach')
  pts=[(22.5,-1),(22.5,h+1),(w+(w-23)/24,h+1),(23,0)]
  if mut=='wedge_reverse':pts=[(22.5,-1),(22.5,h+1),(23,h),(w+(w-23)/24,-1)]
  if mut=='wedge_mirror':pts=[(66-y,z) for y,z in pts]
  plane=cq.Plane(origin=(x,0,0),xDir=(0,1,0),normal=(1,0,0))
  wedge=cq.Workplane(plane).polyline(pts).close().extrude(X-x).val()
  c=c.cut(wedge).clean()
 s=cq.Solid.makeBox(L,W,h).cut(c).clean()
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,0,51,1,(0,1,0)),cut_projection(s,0,65,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0314.step')
