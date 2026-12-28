from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def cyl(r,l,x,y,z):return cq.Solid.makeCylinder(r,l,V(x,y,z),V(1,0,0))
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0304')
 frame=cq.Solid.makeBox(120+(mut=='frame_l'),64,10).fuse(cq.Solid.makeBox(16,64,55,V(0,0,10)),cq.Solid.makeBox(16,64,55,V(104,0,10))).clean()
 frame=frame.cut(cyl(12+.5*(mut=='left_hole'),18,-1,20,42),cyl(10+.5*(mut=='right_hole'),18,103,42,48)).clean()
 left=cyl(12+.5*(mut=='left_od'),16,0,0,0).fuse(cyl(16+.5*(mut=='flange_od'),4,-4,0,0)).cut(cyl(7+.5*(mut=='left_id'),22,-5,0,0)).clean()
 right=cyl(10+.5*(mut=='right_od'),20+(mut=='right_length'),0,0,0).cut(cyl(6+.5*(mut=='right_id'),23,-1,0,0)).clean()
 a.add(frame,name='P1_FRAME')
 if mut!='missing_left':a.add(right if mut=='swapped_parts' else left,loc=cq.Location(V(-.2*(mut=='left_gap'),20+(mut=='left_y'),42+(mut=='left_z'))),name='P3_RIGHT' if mut=='swap_ids' else 'P2_LEFT')
 if mut!='missing_right':a.add(left if mut=='swapped_parts' else right,loc=cq.Location(V(104+.5*(mut=='right_x'),42+(mut=='right_y'),48+(mut=='right_z'))),name='P2_LEFT' if mut=='swap_ids' else 'P3_RIGHT')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};raw={}
 low=[-15.,-10.,-10.];high=[140.,80.,75.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  if lo+1e-6<coord<hi-1e-6:sec[n]=raw[n]=cut_projection(s,axis,coord,observer,xdir)
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec,raw
def views(a,d):
 whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),hlr(whole,(-1,0,0),(0,-1,0)),full_cut(d,1,20,-1,(1,0,0)),full_cut(d,1,42,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0304.step')
