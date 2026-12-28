"""One base with integral large post; separate small support and two cylindrical arc sleeves."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def wedge(ri,ro,h,a,b):
 out=cq.Solid.makeCylinder(ro,h,angleDegrees=b-a).cut(cq.Solid.makeCylinder(ri,h,angleDegrees=b-a))
 return out.rotate((0,0,0),(0,0,1),a).clean()
def parts(m=None):
 base=cq.Solid.makeBox(150+(m=='base_length'),80,8).fuse(cq.Solid.makeCylinder(15+(m=='post_radius'),22,V(35,40,8))).cut(cq.Solid.makeCylinder(11,4,V(100,40,4))).clean()
 wrap=wedge(15+(.2 if m=='wrap_gap' else -.2 if m=='wrap_overlap' else 0),20,17,20+(m=='wrap_start'),380 if m=='wrap_close' else 240+(m=='wrap_end'))
 foot=cq.Solid.makeCylinder(11,4).fuse(cq.Solid.makeCylinder(9,17,V(0,0,4))).clean()
 sector=wedge(9+(.2 if m=='sector_gap' else -.2 if m=='sector_overlap' else 0),14,11,35+(m=='sector_start'),115+(m=='sector_end'))
 return base,wrap,foot,sector
def make_model(path,m=None):
 b,w,ft,s=parts(m);a=cq.Assembly(name='SPURV_0324');a.add(b,name='P1_BASE')
 if m!='missing_wrap':a.add(w,loc=cq.Location(V(35+(m=='wrap_shift'),40,10+(m=='wrap_z'))),name='P4_SECTOR' if m=='swap_names' else 'P2_WRAP')
 if m!='missing_support':a.add(ft,loc=cq.Location(V(100,40,4+(.2 if m=='support_gap' else -.2 if m=='support_overlap' else 0))),name='P3_SUPPORT')
 if m!='missing_sector':a.add(s,loc=cq.Location(V(100+(m=='sector_shift'),40,11+(m=='sector_z'))),name='P2_WRAP' if m=='swap_names' else 'P4_SECTOR')
 if m=='extra_sector':a.add(s,loc=cq.Location(V(125,20,11)),name='P5_EXTRA')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
  d[c.name]=c.toCompound()
 return a,d
def full_cut(d,coord):
 normal=(-1,0,0);xdir=(0,-1,0);remain=[];sec={};box=cq.Solid.makeBox(180-coord,120,60,V(coord,-20,-10))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox()
  if b.xmin+1e-6<coord<b.xmax-1e-6:sec[n]=cut_projection(s,0,coord,-1,xdir)
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 assert remain and sec
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 whole=a.toCompound()
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,35),full_cut(d,100)
if __name__=='__main__':make_model(ROOT/'SPURV-0324.step')
