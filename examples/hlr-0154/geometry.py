"""Civilian drilling jig plate assembly; nominal authored demonstration only."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_PLATE','P2_SMALL_BUSH','P3_LARGE_BUSH','P4_SIDE_STOP','P5_TIE_F','P5_TIE_R'];V=cq.Vector
def cyl(d,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(d/2,z1-z0,V(x,y,z0))
def bush(d,di,flg,h,t):return cyl(d,0,h).fuse(cyl(flg,h,h+t)).cut(cyl(di,-1,h+t+1)).clean()
def parts(m=None):
 plate=cq.Solid.makeBox(124,74,14)
 for x,y in R['plate']['mount_centers']:plate=plate.cut(cyl(7,-1,15,x+(1 if m=='mount_shift' else 0),y))
 for i,((x,y),d) in enumerate(zip(R['plate']['seat_centers'],R['plate']['seat_diameters'])):
  plate=plate.cut(cyl(d+(0.4 if m=='seat_wrong_diameter' and i==1 else 0),-1,15,x+(1 if m=='seat_shift' and i==0 else 0),y))
 for x,y in R['plate']['fastener_centers']:plate=plate.cut(cyl(6.4,-1,15,x,y))
 a=bush(18,8,26,14,3);b=bush(24,12+(1 if m=='bore_wrong' else 0),32,14,4)
 stop=cq.Solid.makeBox(16,20,15,V(104,27,14))
 for i,(x,y) in enumerate(R['stop']['hole_centers']):
  if m=='stop_missing_hole' and i==1:continue
  stop=stop.cut(cyl(6.4,13,30,x,y-(1 if m=='stop_hole_shift' and i==1 else 0)))
 tie=cyl(6,2,29).fuse(cyl(10,29,32)).clean()
 return [x.clean() for x in (plate,a,b,stop,tie)]
def make_model(path,m=None):
 plate,a,b,stop,tie=parts(m);root=cq.Assembly(name='SPURV_0154');root.add(plate,name=NAMES[0])
 root.add(b if m=='swap_bush' else a,loc=cq.Location(V(32+(1 if m=='bush_shift' else 0),37,1 if m=='bush_lift' else 0)),name=NAMES[1])
 root.add(a if m=='swap_bush' else b,loc=cq.Location(V(86,37,0)),name=NAMES[2])
 root.add(stop,loc=cq.Location(V(0,1 if m=='stop_shift' else 0,0)),name=NAMES[3])
 for i,y in enumerate((31,43)):
  if m=='tie_missing' and i:continue
  root.add(tie,loc=cq.Location(V(112,y+(1 if m=='tie_shift' and i else 0),0)),name=NAMES[4+i] if m!='tie_swap_address' else NAMES[5-i])
 root.save(str(path),exportType='STEP',mode='default');return root
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d,'unexpected tree';d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,obs,xdir,uncut=()):
 normal=tuple(obs if k==axis else 0 for k in range(3));remain=[];sec={}
 for n,sh in d.items():
  ss=sh.Solids()[0];b=ss.BoundingBox();lo=(b.xmin,b.ymin,b.zmin)[axis];hi=(b.xmax,b.ymax,b.zmax)[axis]
  if lo<coord<hi:
   if n in uncut:remain.append(ss);continue
   sec[n]=cut_projection(ss,axis,coord,obs,xdir)
   v=[-10,-10,-10];ext=[150,100,60]
   if obs==-1:v[axis]=coord;ext[axis]=150
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 aa,sa=full_cut(d,1,37,-1,(1,0,0));bb,sb=full_cut(d,0,112,-1,(0,-1,0),uncut=(NAMES[4],NAMES[5]))
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0154.step')
