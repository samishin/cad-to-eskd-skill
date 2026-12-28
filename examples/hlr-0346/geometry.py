"""Actual civil educational 3-component stand, no modeled weld bead."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
NAMES=['P1_BASE','P2_ANGLE','P3_CHANNEL']
def shape_data(mut=None):
 ans=[]
 for n in NAMES:
  boxes=R['nominal_solids_axis_aligned_box_union'][n];origin=boxes[0]['min'];parts=[]
  for i,b in enumerate(boxes):
   x,y,z=b['min'];X,Y,Z=b['max']
   if n=='P2_ANGLE' and i==1 and mut=='angle_mirror':y,Y=15,20
   if n=='P3_CHANNEL' and i>0 and mut=='channel_closed':x,X=60,88
   if n=='P3_CHANNEL' and i==2 and mut=='missing_wall':continue
   if n=='P2_ANGLE' and i==1 and mut=='thinner_angle':Y-=1
   parts.append(cq.Solid.makeBox(X-x,Y-y,Z-z,V(x-origin[0],y-origin[1],z-origin[2])))
  s=parts[0]
  for part in parts[1:]:s=s.fuse(part)
  s=s.clean();assert s.isValid() and len(s.Solids())==1
  v=list(origin)
  if n=='P3_CHANNEL':
   v[1]+={'channel_shift':1,'channel_overlap':-1}.get(mut,0);v[0]+=2*(mut=='channel_x_shift')
  if n=='P2_ANGLE':v[2]+=.2*(mut=='angle_lift')
  ans.append((n,s,V(*v)))
 return ans
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0346')
 for n,s,v in shape_data(mut):
  if n=='P3_CHANNEL' and mut=='missing_channel':continue
  name={'P2_ANGLE':'P3_CHANNEL','P3_CHANNEL':'P2_ANGLE'}.get(n,n) if mut=='swapped_ids' else n
  a.add(s,loc=cq.Location(v),name=name)
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={}
 low=[-5.,-5.,-5.];high=[145.,95.,39.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  if lo+1e-6<coord<hi-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 w=a.toCompound()
 return hlr(w,(0,-1,0),(1,0,0)),hlr(w,(0,0,1),(1,0,0)),full_cut(d,0,35,1,(0,1,0)),full_cut(d,1,48,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0346.step')
