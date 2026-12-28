from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',ROOT.parents[1]/'recovery/preview26-corrected218/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 L=140+(mut=='plate_length');W=90+(mut=='plate_width');t=14+.5*(mut=='plate_thickness')
 x=85+.5*(mut=='boss_shift_x');y=48+.5*(mut=='boss_shift_y');r=26+.5*(mut=='boss_radius');h=24+.5*(mut=='boss_height')
 s=cq.Solid.makeBox(L,W,t).fuse(cq.Solid.makeCylinder(r,h,V(x,y,t))).clean()
 pts=[tuple(q) for q in R['slot']['vertices_xy_mm']]
 if mut=='mirror_slot':pts=[(170-x,y) for x,y in reversed(pts)]
 if mut=='short_slot':pts=[(68,39),(101,39),(107,43),(107,55),(101,59),(68,59),(62,53),(62,45)]
 if mut=='polygon_vertex':pts[2]=(112,44)
 if mut=='slot_shift_y':pts=[(x,y+.5) for x,y in pts]
 if mut=='extra_opposite_outlet':pts[-1]=(57,45);pts[-2]=(57,53)
 floor=8+.5*(mut=='floor') if mut!='through_slot' else -1
 cut=cq.Workplane('XY').workplane(offset=floor).polyline(pts).close().extrude(t+h+2-floor).val()
 s=s.cut(cut).clean()
 if mut!='missing_chamfer':
  xx=75+(mut=='chamfer_shift');length=16+(mut=='chamfer_length');c=1.5+.25*(mut=='chamfer_size');zc=t+h;yc=39+.5*(mut=='wrong_edge')
  if mut=='full_edge_chamfer':xx=68;length=33
  if mut=='opposite_chamfer':yc=59;sign=1
  else:sign=-1
  plane=cq.Plane(origin=(xx,0,0),xDir=(0,1,0),normal=(1,0,0))
  zz=c*(.6 if mut=='chamfer_angle' else 1)
  wedge=cq.Workplane(plane).polyline([(yc,zc-zz),(yc+sign*c,zc),(yc+sign*c,zc+1),(yc,zc+1)]).close().extrude(length).val()
  s=s.cut(wedge).clean()
 assert s.isValid() and len(s.Solids())==1,(mut,s.isValid())
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,49,-1,(1,0,0)),cut_projection(s,0,83,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0296.step')
