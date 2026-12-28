"""Named civilian hinge clamp arm assembly, nominal only."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_EAR_L','P2_EAR_R','P3_ARM','P4_BUSH','P5_PIN','P6_SPACER_L','P7_SPACER_R'];V=cq.Vector
POSES=[(0,0,0),(60,0,0),(25,0,0),(25,28,26),(0,28,26),(12,28,26),(45,28,26)]
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def xc(d,a,b,y=0,z=0):return cq.Solid.makeCylinder(d/2,b-a,V(a,y,z),V(1,0,0))
def zc(d,a,b,x,y):return cq.Solid.makeCylinder(d/2,b-a,V(x,y,a))
def ring(d,di,h):return xc(d,0,h).cut(xc(di,-1,h+1)).clean()
def parts(m=None):
 ears=[]
 for i,e in enumerate(R['ears']):
  w=e['x'][1]-e['x'][0];a=box(0,w,*e['base_y'],0,8).fuse(box(0,w,*e['upper_y'],8,e['upper_z']))
  a=a.cut(xc(12.4+(1 if m=='ear_wrong_bore' and i==1 else 0),-1,w+1,28+(1 if m=='ear_axis_shift' and i==0 else 0),26))
  for j,y in enumerate(e['mount_y']):
   if m=='mount_missing' and i==1 and j==1:continue
   a=a.cut(zc(e['mount_d'],-1,9,w/2,y+(1 if m=='mount_shift' and i==0 and j==0 else 0)))
  ears.append(a.clean())
 arm=box(0,20,12,70,16,38).fuse(box(3,17,70,92,16,38))
 arm=arm.cut(xc(16.2,-1,21,28,26+(1 if m=='arm_axis_shift' else 0))).cut(zc(7,-1,40,10,82+(1 if m=='tail_hole_shift' else 0))).clean()
 return [*ears,arm,ring(16,12.2+(1 if m=='bush_wrong_bore' else 0),20),xc(12,0,79).fuse(xc(20,-5,0)).clean(),ring(20,12.3,13),ring(22,12.3,15)]
def make_model(path,m=None):
 pp=parts(m);root=cq.Assembly(name='SPURV_0163')
 for i,(sh,n,xyz) in enumerate(zip(pp,NAMES,POSES)):
  if m=='spacer_missing' and i==6:continue
  if m=='swap_spacers' and i in (5,6):sh=pp[11-i]
  if m=='swap_ears' and i in (0,1):sh=pp[1-i]
  if m=='bush_shift' and i==3:xyz=(26,28,26)
  if m=='pin_shift' and i==4:xyz=(1,28,26)
  if m=='spacer_shift' and i==5:xyz=(12,29,26)
  if m=='swap_addresses' and i in (5,6):n=NAMES[11-i]
  root.add(sh,name=n,loc=cq.Location(V(*xyz)))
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
   v=[-10,-10,-10];ext=[130,130,80]
   if obs==-1:v[axis]=coord;ext[axis]=130
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 aa,sa=full_cut(d,1,28,-1,(1,0,0),uncut=(NAMES[4],))
 bb,sb=full_cut(d,0,35,-1,(0,-1,0))
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0163.step')
