"""Static civil shell with distinct insert bottom and two identical external ears."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def parts(mut=None):
 shell=cq.Solid.makeBox(120,90,46).cut(cq.Solid.makeBox(112-2*(mut=='shell_thick'),82,48,V(4+(mut=='shell_thick'),4,-1)))
 bottom=cq.Solid.makeBox(112-(mut=='short_bottom'),82,5+(mut=='bottom_thick'))
 ear=cq.Solid.makeBox(22,24,5).cut(cq.Solid.makeCylinder(4+.5*(mut=='ear_hole_d'),7,V(11+(mut=='ear_hole_x'),12,-1)))
 return shell.clean(),bottom.clean(),ear.clean()
def make_model(path,mut=None):
 shell,bottom,ear=parts(mut);a=cq.Assembly(name='SPURV_0266')
 a.add(shell,name='P1_SHELL')
 if mut!='missing_bottom':a.add(bottom,loc=cq.Location(V(4+(mut=='bottom_shift'),4,5+(mut=='bottom_lift'))),name='P2_BOTTOM')
 for n,x in (('P3_EAR_LEFT',-22),('P3_EAR_RIGHT',120)):
  if mut=='missing_ear' and x==120:continue
  if mut=='swap_ears':n='P3_EAR_RIGHT' if x==-22 else 'P3_EAR_LEFT'
  a.add(ear,loc=cq.Location(V(x+(mut=='ear_gap' and x==120),30+(mut=='ear_shift' and x==120),16)),name=n)
 if mut=='extra_bead':a.add(cq.Solid.makeBox(1,1,1),loc=cq.Location(V(4,4,10)),name='WELD_FAKE')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence'
  d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-32.,-10.,-10.];high=[152.,100.,56.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  if lo+1e-6<coord<hi-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 assert remain and sec
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 whole=a.toCompound()
 f=hlr(whole,(0,-1,0),(1,0,0));t=hlr(whole,(0,0,1),(1,0,0))
 return f,t,full_cut(d,1,42,-1,(1,0,0)),full_cut(d,0,60,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0266.step')
