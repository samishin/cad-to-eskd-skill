"""Actual civil stepped base and two perpendicular plates; educational nominal contacts."""
from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview29-integration-check/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
NAMES=['P1_BASE','P2_X','P3_Y','P4_A','P5_B']
def shape_data(mut=None):
 data=[R['base_box_mm'],*R['plates_mm']]
 ans=[]
 for i,(x,y,z,dx,dy,dz) in enumerate(data,1):
  p=cq.Solid.makeBox(dx,dy,dz)
  if i==1:
   for j,(cx,cy,cz,sx,sy,sz) in enumerate(R['base_pads_mm']):
    if mut=='missing_pad' and j==1:continue
    p=p.fuse(cq.Solid.makeBox(sx,sy,sz-.5*(mut=='short_pad' and j==0),V(cx,cy,cz)))
  for g in R['locators']:
   if i not in g['layers']:continue
   if mut=='missing_hole' and i==3:continue
   x0,y0=g['center_mm'];rad=g['diameter_mm']/2+.25*(mut=='hole_radius' and i==2 and g['position']==5)
   p=p.cut(cq.Solid.makeCylinder(rad,dz+2,V(x0-x+.5*(mut=='misaligned_hole' and i==2 and g['position']==4),y0-y,-1)))
  ans.append((p.clean(),V(x,y,z),NAMES[i-1]))
 for i,g in enumerate(R['locators'],4):
  x,y=g['center_mm'];r=g['diameter_mm']/2;z=g['length_mm']
  r+=.2*(mut=='pin_radius' and i==5);z-=.5*(mut=='pin_short' and i==4)
  ans.append((cq.Solid.makeCylinder(r,z),V(x,y,0),NAMES[i-1]))
 return ans
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0323')
 for i,(p,v,n) in enumerate(shape_data(mut),1):
  if i==3 and mut=='missing_plate' or i==5 and mut=='missing_pin':continue
  if mut=='swap_ids' and i>=4:n=NAMES[8-i]
  loc=V(v.x+.5*(mut=='pin_shift' and i==5),v.y+.4*(mut=='plate_shift' and i==2),v.z+.1*(mut=='plate_gap' and i==3)+.2*(mut=='pin_lift' and i==4))
  a.add(p,loc=cq.Location(loc),name=n)
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 # ГОСТ 2.305-2008 §9.6: longitudinal cut locator pins are shown uncut.
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};raw={}
 low=[-5.,-5.,-5.];high=[115.,85.,25.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  cut=lo+1e-6<coord<hi-1e-6
  if cut:raw[n]=cut_projection(s,axis,coord,observer,xdir)
  if cut and n in ('P4_A','P5_B'):
   assert abs(([b.center.x,b.center.y,b.center.z][axis])-coord)<1e-6,'off-axis pin section'
   remain.append(s);continue
  if cut:sec[n]=raw[n]
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec,raw
def views(a,d):
 w=a.toCompound();return hlr(w,(0,-1,0),(1,0,0)),hlr(w,(0,0,1),(1,0,0)),full_cut(d,1,39,-1,(1,0,0)),full_cut(d,0,85,1,(0,1,0)),full_cut(d,0,55,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0323.step')
