"""Civilian double-supported roller assembly; six named XCAF occurrences."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
NAMES=['P1_FORK','P2_ROLLER','P3_AXLE','P4_BUSH_L','P4_BUSH_R','P5_NUT']
V=cq.Vector;XD=V(1,0,0)
def cyl(r,a,b,y=30,z=36):return cq.Solid.makeCylinder(r,b-a,V(a,y,z),XD)
def hexsolid(af,a,b):
 r=af/math.sqrt(3);pts=[(30+r*math.cos(math.radians(30+i*60)),36+r*math.sin(math.radians(30+i*60))) for i in range(6)]
 return cq.Workplane("YZ",origin=(a,0,0)).polyline(pts).close().extrude(b-a).val()
def parts(m=None):
 base=cq.Solid.makeBox(100,60,10)
 for x,y in R['fork']['mount_xy']:base=base.cut(cq.Solid.makeCylinder(3.5,12,V(x+(1 if m=='mount_shift' else 0),y,-1)))
 for a,b in [(0,12),(88,100)]:
  ear=cq.Solid.makeBox(b-a,40,26,V(a,10,10)).fuse(cyl(20,a,b))
  base=base.fuse(ear.cut(cyl(6,a-1,b+1,30+(1 if m=='ear_axis' and a else 0),36)))
 roller=cyl(20,15,85).cut(cyl(8,14,86)).cut(cyl(10,14,27 if m!='seat_depth' else 28)).cut(cyl(10,73,86))
 axle=cyl(6,0,105).fuse(hexsolid(19,-5,0))
 bush=cyl(10,0,12,0,0).cut(cyl(6,-1,13,0,0))
 nut=hexsolid(19,100,105).cut(cyl(6,99,106))
 return [s.clean() for s in (base,roller,axle,bush,nut)]
def make_model(path,m=None):
 base,roller,axle,bush,nut=parts(m);a=cq.Assembly(name='SPURV_0097')
 a.add(base,name=NAMES[0])
 a.add(roller,loc=cq.Location(V(1 if m=='roller_shift' else 0,0,0)),name=NAMES[1])
 a.add(axle,name=NAMES[2])
 for i,x in enumerate((15,73)):
  if m=='bush_missing' and i:continue
  name=NAMES[3+i] if m!='bush_swap' else NAMES[4-i]
  a.add(bush,loc=cq.Location(V(x+(1 if m=='bush_shift' and i else 0),30,36)),name=name)
 a.add(nut,loc=cq.Location(V(1 if m=='nut_shift' else 0,0,0)),name=NAMES[5])
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d,'unexpected tree'
  d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,obs,xdir,uncut=()):
 normal=tuple(obs if k==axis else 0 for k in range(3));remain=[];sec={}
 for n,sh in d.items():
  ss=sh.Solids()[0];b=ss.BoundingBox()
  lo=(b.xmin,b.ymin,b.zmin)[axis];hi=(b.xmax,b.ymax,b.zmax)[axis]
  if lo<coord<hi:
   if n in uncut:remain.append(ss);continue
   sec[n]=cut_projection(ss,axis,coord,obs,xdir)
   v=[-15,-10,-10];ext=[140,90,90]
   if obs==-1:v[axis]=coord;ext[axis]=140
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean()
   assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 whole=a.toCompound()
 aa,sa=full_cut(d,1,30,-1,(1,0,0),uncut=(NAMES[2],NAMES[5]))
 bb,sb=full_cut(d,0,25,-1,(0,-1,0))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0097.step')
