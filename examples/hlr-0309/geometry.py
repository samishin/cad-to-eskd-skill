from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 h=36+.5*(mut=='height')
 s=cq.Solid.makeCylinder(50+.5*(mut=='radius'),h).cut(cq.Solid.makeCylinder(15+.5*(mut=='bore'),h+2,V(0,0,-1))).clean()
 for k,raw in enumerate((R['top_annular_pocket'],R['bottom_annular_pocket'])):
  x,y=raw['center_xy'];ri,ro,dep=[raw[n] for n in ('inner_radius','outer_radius','depth')]
  if mut=='mirror_top' and k==0:x=-x
  if mut=='mirror_bottom' and k:x=-x
  if mut=='top_x' and not k:x+=1
  if mut=='bottom_x' and k:x-=1
  if mut=='top_y' and not k:y+=1
  if mut=='bottom_y' and k:y+=1
  if mut=='top_inner' and not k:ri+=.5
  if mut=='top_outer' and not k:ro+=.5
  if mut=='bottom_inner' and k:ri+=.5
  if mut=='bottom_outer' and k:ro+=.5
  if mut=='top_depth' and not k:dep+=.5
  if mut=='bottom_depth' and k:dep+=.5
  if mut=='top_isolate' and not k:ri=25;ro=29
  if mut=='bottom_communicate' and k:ri=18
  if mut=='missing_bottom' and k:continue
  if mut=='through_pocket' and not k:dep=h+1
  z=h-dep if not k else -1
  tool=cq.Solid.makeCylinder(ro,dep+1,V(x,y,z)).cut(cq.Solid.makeCylinder(ri,dep+3,V(x,y,z-1))).clean()
  s=s.cut(tool).clean()
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,30,1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0309.step')
