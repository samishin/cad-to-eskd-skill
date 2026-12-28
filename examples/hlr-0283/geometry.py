from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def xy(r,a):a=math.radians(a);return r*math.cos(a),r*math.sin(a)
def annular_sector(r0,r1,h,z=0):
 return cq.Solid.makeCylinder(r1,h,V(0,0,z),V(0,0,1),90).cut(cq.Solid.makeCylinder(r0,h+2,V(0,0,z-1))).clean()
def ring(r0,r1,h):
 return cq.Solid.makeCylinder(r1,h).cut(cq.Solid.makeCylinder(r0,h+2,V(0,0,-1))).clean()
def axle(h):return cq.Solid.makeCylinder(4,h).fuse(cq.Solid.makeCylinder(6,3,V(0,0,h))).clean()
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0283');s1=xy(55,30);s2=xy(94,60)
 sec=annular_sector(18,110,8).fuse(annular_sector(35,45+(mut=='track1_radius'),10,8),annular_sector(74,84+(mut=='track2_radius'),20 if mut!='track2_height' else 17,8)).clean()
 for p in (s1,s2):sec=sec.cut(cq.Solid.makeCylinder(4,10,V(*p,-1)))
 a.add(sec.clean(),name='P1_SECTOR')
 roller=ring(4,10 if mut!='roller_diameter' else 10.5,6)
 for i,(p,z) in enumerate(((s1,11),(s2,20)),1):
  if i==2 and mut=='missing_roller':continue
  pp=xy(55,31) if i==1 and mut=='wrong_station' else xy(56,30) if i==1 and mut=='roller_gap' else xy(93,60) if i==2 and mut=='roller_overlap' else (p if mut!='swap_tracks' else s2 if i==1 else s1)
  a.add(roller if mut!='split_definition' or i==1 else ring(4,10,6),name='P2_ROLLER_'+str(i),loc=cq.Location(V(*pp,z+(mut=='roller_lift' and i==2))))
 for i,(p,h) in enumerate(((s1,17),(s2,26)),1):
  if mut=='missing_axle' and i==2:continue
  a.add(axle(h+(mut=='wrong_axle' and i==1)),name=('P3_AXLE_1' if i==1 else 'P4_AXLE_2'),loc=cq.Location(V(*p,0)))
 for i,(p,h) in enumerate(((s1,3),(s2,12)),1):
  hh=(12 if i==1 else 3) if mut=='swap_spacers' else h
  if mut=='missing_spacer' and i==1:continue
  a.add(ring(4,6,hh),name=('P5_SPACER_1' if i==1 else 'P6_SPACER_2'),loc=cq.Location(V(*p,8)))
 if mut=='extra_occurrence':a.add(cq.Solid.makeBox(1,1,1),name='P7_EXTRA',loc=cq.Location(V(5,5,0)))
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
  d[c.name]=c.toCompound()
 return a,d
def full_cut(d,azimuth,observer=-1):
 # True rotated whole assembly, not rotated drawing. Local Y=0 is radial plane.
 normal=(0,observer,0);xdir=(1,0,0);remain=[];sec={};lo=[-120.,-120.,-10.];hi=[120.,120.,40.]
 if observer==1:hi[1]=0.
 else:lo[1]=0.
 box=cq.Solid.makeBox(*(hi[k]-lo[k] for k in range(3)),V(*lo))
 for n,sh in d.items():
  s=sh.Solids()[0].rotate(V(0,0,0),V(0,0,1),-azimuth);bb=s.BoundingBox()
  if bb.ymin+1e-6<0<bb.ymax-1e-6:sec[n]=cut_projection(s,1,0,observer,xdir)
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 assert remain and sec
 return {'full':hlr(cq.Compound.makeCompound(remain),normal,xdir),'sections':sec,'remaining_volume':sum(s.Volume() for s in remain),'azimuth_deg':azimuth,'observer':observer}
def views(a,d):
 whole=a.toCompound()
 return hlr(whole,(0,0,1),(1,0,0)),hlr(whole,(0,-1,0),(1,0,0)),full_cut(d,30),full_cut(d,60)
if __name__=='__main__':make_model(ROOT/'SPURV-0283.step')
