"""Civilian training protective-cover hinge, true interleaved tubular knuckles."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_LEAF_A','P2_LEAF_B','P3_PIN','P4_WASHER_L','P4_WASHER_R','P5_END_RING'];V=cq.Vector;XD=V(1,0,0)
def cyl(r,x0,x1):return cq.Solid.makeCylinder(r,x1-x0,V(x0,0,0),XD)
def vert(r,x,y,z0=-7,z1=-3):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def ring(ro,ri,x0,x1):return cyl(ro,x0,x1).cut(cyl(ri,x0-1,x1+1))
def parts(m=None):
 a=cq.Solid.makeBox(99,28,2.5,V(0,7,-6));b=cq.Solid.makeBox(89,22,2.5,V(5,-29,-6))
 for i,(lo,hi) in enumerate(R['leaf_a']['knuckles_x']):
  if m=='knuckle_shift' and i==1:lo+=1;hi+=1
  branch=ring(6,3.5 if m!='knuckle_bore' else 3.4,lo,hi).fuse(cq.Solid.makeBox(hi-lo,8,2.5,V(lo,0,-6)))
  a=a.fuse(branch)
 for i,(lo,hi) in enumerate(R['leaf_b']['knuckles_x']):
  if m=='knuckle_missing' and i:continue
  branch=ring(6,3.5,lo,hi).fuse(cq.Solid.makeBox(hi-lo,8,2.5,V(lo,-8,-6)));b=b.fuse(branch)
 for x,y in R['leaf_a']['mount_xy']:a=a.cut(vert(3,x+(1 if m=='mount_shift' else 0),y))
 for x,y in R['leaf_b']['mount_xy']:b=b.cut(vert(2.75,x,y))
 slotx=50+(1 if m=='slot_shift' else 0);sl=cq.Solid.makeBox(7,5,4,V(slotx-3.5,-22.5,-7)).fuse(vert(2.5,slotx-3.5,-20)).fuse(vert(2.5,slotx+3.5,-20));b=b.cut(sl)
 pin=cyl(3,-2,103).fuse(cyl(5,-6,-2));wash=ring(6,3.1,0,2);end=ring(5,3.1,101,103)
 return [s.clean() for s in (a,b,pin,wash,end)]
def make_model(path,m=None):
 a,b,pin,wash,end=parts(m);root=cq.Assembly(name='SPURV_0134');root.add(a,name=NAMES[0]);root.add(b,loc=cq.Location(V(1 if m=='leaf_shift' else 0,0,0)),name=NAMES[1]);root.add(pin,loc=cq.Location(V(1 if m=='pin_shift' else 0,0,0)),name=NAMES[2])
 for i,x in enumerate((-2,99)):
  if m=='washer_missing' and i:continue
  root.add(wash,loc=cq.Location(V(x+(1 if m=='washer_shift' and i else 0),0,0)),name=NAMES[3+i] if m!='washer_swap' else NAMES[4-i])
 root.add(end,loc=cq.Location(V(1 if m=='ring_shift' else 0,0,0)),name=NAMES[5]);root.save(str(path),exportType='STEP',mode='default');return root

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
   v=[-15,-40,-20];ext=[140,90,50]
   if obs==-1:v[axis]=coord;ext[axis]=140
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec

def views(a,d):
 whole=a.toCompound(); aa,sa=full_cut(d,1,0,-1,(1,0,0),uncut=(NAMES[2],NAMES[3],NAMES[4]));bb,sb=full_cut(d,0,50,-1,(0,-1,0))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0134.step')
