from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview26-corrected218/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def plates(mut=None):
 ans=[]
 for i,(x,y,z,dx,dy,dz) in enumerate(R['plates_mm'],1):
  p=cq.Solid.makeBox(dx,dy,dz)
  for g in R['groups']:
   if i not in g['layers']:continue
   for j,(cx,cy) in enumerate(g['centers_mm']):
    if mut=='missing_hole' and i==3 and j==2:continue
    shift=.5*(mut=='misaligned_hole' and i==2 and j==0 and g['position']==5)
    rad=g['shank_d_mm']/2+.25*(mut=='hole_radius' and i==1 and j==0 and g['position']==4)
    p=p.cut(cq.Solid.makeCylinder(rad,dz+2,V(cx-x+shift,cy-y,-1)))
  ans.append(p.clean())
 return ans
def rivet(g,mut=None):
 d,z=g['shank_d_mm'],g['grip_mm'];b,bh=g['bottom_head_d_h_mm'];t,th=g['top_head_d_h_mm']
 if mut=='B_grip' and g['position']==5:z-=.5
 if mut=='head_diameter' and g['position']==5:t+=1
 if mut=='head_height' and g['position']==4:bh+=.4
 if mut=='shank_radius' and g['position']==4:d-=.5
 return cq.Solid.makeCylinder(d/2,z,V(0,0,0)).fuse(cq.Solid.makeCylinder(b/2,bh,V(0,0,-bh)),cq.Solid.makeCylinder(t/2,th,V(0,0,z))).clean()
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0280')
 for i,(p,data,n) in enumerate(zip(plates(mut),R['plates_mm'],['P1_BASE','P2_MIDDLE','P3_TOP']),1):
  if i==3 and mut=='missing_plate':continue
  x,y,z=data[:3];a.add(p,loc=cq.Location(V(x+.5*(mut=='plate_shift' and i==3),y,z+.2*(mut=='plate_gap' and i==2))),name=n)
 for g in R['groups']:
  p=rivet(g,mut)
  for j,((x,y),n) in enumerate(zip(g['centers_mm'],R['parts'][g['position']-1]['occurrences'])):
   if mut=='missing_rivet' and n=='P5_B3':continue
   if mut=='swap_ids' and n in ('P5_B1','P5_B2'):n='P5_B2' if n=='P5_B1' else 'P5_B1'
   q=rivet(R['groups'][0]) if mut=='wrong_rivet_type' and n=='P5_B3' else p
   a.add(q,loc=cq.Location(V(x+.5*(mut=='rivet_shift' and n=='P5_B3'),y,.2*(mut=='rivet_lift' and n=='P4_A2'))),name=n)
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 # ISO/ESKD §9.6: longitudinally cut rivets retained intact; other actual solids clipped.
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};raw={}
 low=[-10.,-10.,-10.];high=[170.,80.,25.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 box=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  cut=lo+1e-6<coord<hi-1e-6
  if cut:raw[n]=cut_projection(s,axis,coord,observer,xdir)
  # Current authorized planes cross exactly shank axis for every intersected rivet.
  if cut and n.startswith(('P4_','P5_')):
   assert abs(([b.center.x,b.center.y,b.center.z][axis])-coord)<1e-6,'off-axis fastener section requires separate convention'
   remain.append(s);continue
  if cut:sec[n]=raw[n]
  rs=s.intersect(box).clean()
  if rs.Solids():remain.extend(rs.Solids())
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec,raw
def views(a,d):
 whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,20,-1,(1,0,0)),full_cut(d,0,95,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0280.step')
