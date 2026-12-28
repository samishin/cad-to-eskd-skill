"""Civilian training circular positioning base with six named XCAF occurrences."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_BASE','P2_DISK','P3_BUSH','P4_CLAMP','P5_PIN_L','P5_PIN_R'];V=cq.Vector

def cyl(r,z0,z1,x=60,y=50):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def index_xy():return [(60+35*math.cos(math.radians(a)),50+35*math.sin(math.radians(a))) for a in R['disk']['angles_deg']]
def parts(m=None):
 base=cq.Solid.makeBox(120,100,10).fuse(cyl(40,10,16)).cut(cyl(6,-1,17))
 for x,y in R['base']['mount_xy']:base=base.cut(cyl(3.5,-1,11,x+(1 if m=='mount_shift' else 0),y))
 disk=cyl(45,16,26).cut(cyl(12,15,27))
 for i,(x,y) in enumerate(index_xy()):
  if m=='index_missing' and i==1:continue
  disk=disk.cut(cyl(2.5,15,27,x+(1 if m=='index_shift' and i==1 else 0),y))
 for x,y in R['pins']['xy']:disk=disk.cut(cyl(2.75,15,27,x,y+(1 if m=='pin_bore_shift' and x==78 else 0)))
 bush=cyl(12,16,26).cut(cyl(6,15,27));clamp=cyl(24,26,32).cut(cyl(6,25,33))
 for x,y in R['pins']['xy']:clamp=clamp.cut(cyl(2.75,25,33,x,y))
 pin=cyl(2.5,16,32,0,0).fuse(cyl(4.5,32,36,0,0))
 return [s.clean() for s in (base,disk,bush,clamp,pin)]
def make_model(path,m=None):
 base,disk,bush,clamp,pin=parts(m);a=cq.Assembly(name='SPURV_0121')
 a.add(base,name=NAMES[0]);a.add(disk,loc=cq.Location(V(1 if m=='disk_shift' else 0,0,0)),name=NAMES[1]);a.add(bush,loc=cq.Location(V(1 if m=='bush_shift' else 0,0,0)),name=NAMES[2]);a.add(clamp,loc=cq.Location(V(0,1 if m=='clamp_shift' else 0,0)),name=NAMES[3])
 for i,(x,y) in enumerate(R['pins']['xy']):
  if m=='pin_missing' and i:continue
  a.add(pin,loc=cq.Location(V(x,y+(1 if m=='pin_shift' and i else 0),0)),name=NAMES[4+i] if m!='pin_swap' else NAMES[5-i])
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
   v=[-15,-15,-15];ext=[160,140,100]
   if obs==-1:v[axis]=coord;ext[axis]=160
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec

def views(a,d):
 whole=a.toCompound(); aa,sa=full_cut(d,1,50,-1,(1,0,0),uncut=(NAMES[4],NAMES[5]));bb,sb=full_cut(d,0,60,-1,(0,-1,0))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0121.step')
