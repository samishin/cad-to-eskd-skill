from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def body(mut=None):
 s=cq.Solid.makeCylinder(65+(mut=='base_radius'),8+.5*(mut=='base_thickness'))
 for i,row in enumerate(R['ribs']):
  if mut=='missing_III' and i==2:continue
  a,b=row['angles_deg'];pts=[tuple(q) for q in row['section_r_z']]
  if mut=='I_shift' and i==0:a+=2;b+=2
  if mut=='II_span' and i==1:b+=2
  if mut=='III_shift' and i==2:a-=2;b-=2
  if mut=='I_height' and i==0:pts=[(r,z+1 if z>8 else z) for r,z in pts]
  if mut=='II_no_slope' and i==1:pts[-1]=(48,30)
  if mut=='II_reverse_slope' and i==1:pts[-1]=(44,30)
  if mut=='III_step_height' and i==2:pts=[(r,z+1 if z==19 else z) for r,z in pts]
  if mut=='III_step_width' and i==2:pts=[(r+1 if r==51 else r,z) for r,z in pts]
  q=cq.Workplane('XZ').polyline(pts).close().revolve(b-a,(0,0),(0,1)).val().rotate(V(0,0,0),V(0,0,1),a)
  s=s.fuse(q).clean()
 for i,p in enumerate(R['pads']):
  if mut=='missing_P2' and i==1:continue
  x,y,l,w,h=[p[k] for k in ('x0','y0','length','width','top_z')]
  if mut=='P1_shift' and i==0:x+=1
  if mut=='P2_height' and i==1:h+=1
  if mut=='P2_width' and i==1:w+=1
  s=s.fuse(cq.Solid.makeBox(l,w,h-8,V(x,y,8))).clean()
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0))]+[cut_projection(s.rotate(V(0,0,0),V(0,0,1),-angle),1,0,-1,(1,0,0)) for angle in (45,167.5,280)]
if __name__=='__main__':model(ROOT/'SPURV-0300.step')
