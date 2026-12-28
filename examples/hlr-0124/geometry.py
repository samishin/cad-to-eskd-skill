"""Civilian training keyed sleeve coupling with two different bushes and repeated keys/pins."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_SHAFT_L','P2_SHAFT_R','P3_SLEEVE','P4_BUSH_L','P5_BUSH_R','P6_KEY_L','P6_KEY_R','P7_PIN_L','P7_PIN_R'];V=cq.Vector;XD=V(1,0,0)
def cyl(r,x0,x1):return cq.Solid.makeCylinder(r,x1-x0,V(x0,0,0),XD)
def rad(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def parts(m=None):
 shafts=[]
 for i,(lo,hi) in enumerate(((0,45),(55,100))):
  x=20 if i==0 else 60
  shafts.append(cyl(10,lo,hi).cut(cq.Solid.makeBox(20,6,5,V(x+(1 if m=='keyway_shift' and i else 0),-3,7))))
 sleeve=cyl(24,15,85)
 for lo,hi,r in ((15,45,15),(45,55,12),(55,85,17)):sleeve=sleeve.cut(cyl(r,lo,hi))
 for x in (30,70):sleeve=sleeve.cut(rad(2.25,-29,-12,x+(1 if m=='pin_hole_shift' and x==70 else 0)))
 bushes=[]
 for i,(lo,hi,r,x) in enumerate(((15,45,15,20),(55,85,17,60))):
  b=cyl(r,lo,hi).cut(cyl(10,lo-1,hi+1)).cut(cq.Solid.makeBox(20,6,6,V(x,-3,7+(1 if m=='bush_slot_shift' and i else 0))))
  b=b.cut(rad(2.25,-29,-12,30 if i==0 else 70));bushes.append(b)
 key=cq.Solid.makeBox(20,6,5,V(0,-3,7));pin=rad(2,-24,-12).fuse(rad(4,-28,-24))
 return [s.clean() for s in (*shafts,sleeve,*bushes,key,pin)]
def make_model(path,m=None):
 l,r,s,b1,b2,key,pin=parts(m);a=cq.Assembly(name='SPURV_0124')
 a.add(l,name=NAMES[0]);a.add(r,loc=cq.Location(V(1 if m=='shaft_shift' else 0,0,0)),name=NAMES[1]);a.add(s,name=NAMES[2]);a.add(b1,name=NAMES[3]);a.add(b2,loc=cq.Location(V(1 if m=='bush_shift' else 0,0,0)),name=NAMES[4]);
 for i,x in enumerate((20,60)):
  if m=='key_missing' and i:continue
  a.add(key,loc=cq.Location(V(x+(1 if m=='key_shift' and i else 0),0,0)),name=NAMES[5+i] if m!='key_swap' else NAMES[6-i])
 for i,x in enumerate((30,70)):
  if m=='pin_missing' and i:continue
  a.add(pin,loc=cq.Location(V(x,1 if m=='pin_shift' and i else 0,0)),name=NAMES[7+i] if m!='pin_swap' else NAMES[8-i])
 a.save(str(path),exportType='STEP',mode='default');return a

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
   v=[-15,-40,-40];ext=[130,90,90]
   if obs==-1:v[axis]=coord;ext[axis]=130
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec

def views(a,d):
 whole=a.toCompound(); aa,sa=full_cut(d,1,0,-1,(1,0,0),uncut=(NAMES[0],NAMES[1],NAMES[5],NAMES[6],NAMES[7],NAMES[8]));bb,sb=full_cut(d,0,30,-1,(0,-1,0),uncut=(NAMES[7],))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(-1,0,0),(0,-1,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0124.step')
