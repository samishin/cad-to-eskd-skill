"""One real stepped hex part with two separate blind face bores, symbolic thread proxy."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
ANGLE=math.degrees(math.atan2(20,-15))
def blank(mut=None):
 f=cq.Solid.makeCylinder(36+(mut=='flange_radius'),12+(mut=='flange_height'))
 c=cq.Solid.makeCylinder(29+(mut=='collar_radius'),7+(mut=='collar_height'),V(0,0,12))
 ar=(44+(mut=='hex_width'))/math.sqrt(3);phase=30+(15 if mut=='hex_phase' else 0)
 ps=[(ar*math.cos(math.radians(phase+60*k)),ar*math.sin(math.radians(phase+60*k))) for k in range(6)]
 h=cq.Workplane('XY').workplane(offset=19).polyline(ps).close().extrude(17+(mut=='hex_height')).val()
 return f.fuse(c).fuse(h).clean()
def model(path,mut=None):
 s=blank(mut)
 if mut!='no_proxy':
  s=s.cut(cq.Solid.makeCylinder(11+(.3 if mut=='proxy_radius' else 0),38,V(0,0,-1)))
  if mut!='no_lower_chamfer':s=s.cut(cq.Solid.makeCone(12+(.3 if mut=='lower_chamfer' else 0),11,1,V(0,0,0)))
  if mut!='no_upper_chamfer':s=s.cut(cq.Solid.makeCone(11,12+(.3 if mut=='upper_chamfer' else 0),1,V(0,0,35)))
 for i,(cx,cy,r,depth) in enumerate([(24,0,3,7),(-15,20,4,9)]):
  if i==0:
   if mut=='no_O1':continue
   cx+=mut=='O1_x';cy+=mut=='O1_y';r+=.5*(mut=='O1_diameter');depth+=mut=='O1_depth'
   if mut=='common_depth':depth=9
   if mut=='O1_through':depth=37
  else:
   if mut=='no_O2':continue
   cx+=mut=='O2_x';cy+=mut=='O2_y';r+=.5*(mut=='O2_diameter');depth+=mut=='O2_depth'
   if mut=='swap_depths':depth=7
   if mut=='O2_through':depth=37
  if mut=='swap_depths' and i==0:depth=9
  s=s.cut(cq.Solid.makeCylinder(r,depth,V(cx,cy,0)))
  if i==1 and mut!='no_counterbore':
   cr=6+(.5 if mut=='counter_diameter' else 0);cd=3+(mut=='counter_depth')
   if mut=='counter_shift':cx+=1
   s=s.cut(cq.Solid.makeCylinder(cr,cd,V(cx,cy,0)))
 if mut=='extra_hole':s=s.cut(cq.Solid.makeCylinder(3,5,V(0,-25,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1
 return ss[0].Solids()[0]
def cut(s,a):
 rot=s.rotate((0,0,0),(0,0,1),-a);r=cut_projection(rot,1,0,-1,(1,0,0));r['azimuth_deg']=a
 return r
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut(s,0),cut(s,ANGLE)
if __name__=='__main__':model(ROOT/'SPURV-0338.step')
