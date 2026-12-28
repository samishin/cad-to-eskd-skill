from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview27-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0302')
 base=cq.Solid.makeBox(120+(mut=='base_l'),70+(mut=='base_w'),8+.5*(mut=='base_t'))
 ring=cq.Solid.makeCylinder(17+.5*(mut=='ring_od'),18+.5*(mut=='ring_h')).cut(cq.Solid.makeCylinder(10+.5*(mut=='ring_id'),20,V(0,0,-1))).clean()
 bar=cq.Solid.makeBox(41+(mut=='bar_l'),20+(mut=='bar_w'),16+.5*(mut=='bar_h'))
 a.add(base,name='P1_BASE')
 if mut!='missing_ring':a.add(ring,loc=cq.Location(V(30+(mut=='ring_shift'),35,8+.2*(mut=='ring_gap')-.2*(mut=='ring_overlap'))),name='P3_BAR' if mut=='swap_ids' else 'P2_RING')
 if mut!='missing_bar':a.add(bar,loc=cq.Location(V(65+(mut=='bar_shift'),25+(mut=='bar_cross_shift'),8+.2*(mut=='bar_gap'))),name='P2_RING' if mut=='swap_ids' else 'P3_BAR')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};raw={}
 low=[-10.,-10.,-10.];high=[140.,90.,40.]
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
 whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,35,-1,(1,0,0)),full_cut(d,0,30,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0302.step')
