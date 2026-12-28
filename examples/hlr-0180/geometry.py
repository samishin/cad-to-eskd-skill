"""Civil educational two separate V-prisms on an integral guide."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_GUIDE','P2_PRISM_S','P3_PRISM_L','P4_PIN_S','P5_PIN_L'];V=cq.Vector
POSES=[(0,0,0),(14,0,0),(78,0,0),(31,16,0),(96,54.5,0)]
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def zc(d,a,b,x=0,y=0):return cq.Solid.makeCylinder(d/2,b-a,V(x,y,a))
def make_prism(i,m=None):
 e=R['prisms'][i];w=e['x'][1]-e['x'][0];z=e['z'][1];y0,y1=e['v_mouth_y'];v=e['v_apex_yz'];off=1 if m=='v_shift' and i==0 else 0
 solid=box(0,w,*e['y'],*e['z']);slot=e['guide_slot_y'];d=.3 if m=='slot_narrow' and i==1 else 0
 solid=solid.cut(box(-1,w+1,slot[0]+d,slot[1]-d,9,e['guide_slot_top']))
 yy=v[0]+off;zz=v[1]+(1 if m=='v_depth' and i==1 else 0)
 cut=cq.Workplane('YZ',origin=(-1,0,0)).polyline([(y0+off,z+1),(y0+off,z),(yy,zz),(y1+off,z),(y1+off,z+1)]).close().extrude(w+2).val()
 solid=solid.cut(cut)
 xx=e['pin_xy'][0]-e['x'][0];yp=e['pin_xy'][1]+(1 if m=='prism_hole_shift' and i==1 else 0)
 if not (m=='prism_hole_missing' and i==0):solid=solid.cut(zc(e['pin_bore_d']+(1 if m=='prism_bore' and i==0 else 0),9,z+1,xx,yp))
 return solid.clean()
def parts(m=None):
 base=box(0,128,0,68,0,10).fuse(box(6,122,22,46,10,16+(1 if m=='guide_height' else 0)))
 for i,(x,y) in enumerate(R['base']['mount_centers']):
  if m=='mount_missing' and i==0:continue
  base=base.cut(zc(6.5,-1,11,x+(1 if m=='mount_shift' and i==0 else 0),y))
 for i,(x,y,d) in enumerate(R['base']['pin_holes']):base=base.cut(zc(d,-1,11,x,y+(1 if m=='base_pin_shift' and i==1 else 0)))
 a=make_prism(0,m);b=make_prism(1,m)
 p1=zc(5,0,40).fuse(zc(9,40,44)).clean();p2=zc(7,0,44).fuse(zc(10,44,48)).clean()
 return [base.clean(),a,b,p1,p2]
def make_model(path,m=None):
 pp=parts(m);root=cq.Assembly(name='SPURV_0180')
 for i,(sh,n,xyz) in enumerate(zip(pp,NAMES,POSES)):
  if m=='pin_missing' and i==4:continue
  if m=='swap_prisms' and i in (1,2):sh=pp[3-i]
  if m=='swap_pins' and i in (3,4):sh=pp[7-i]
  if m=='prism_shift' and i==2:xyz=(79,0,0)
  if m=='pin_shift' and i==4:xyz=(96,55,0)
  if m=='swap_addresses' and i in (1,2):n=NAMES[3-i]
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
   v=[-10,-10,-10];ext=[160,100,80]
   if obs==-1:v[axis]=coord;ext[axis]=160
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 aa,sa=full_cut(d,0,31,1,(0,1,0),uncut=(NAMES[3],))
 bb,sb=full_cut(d,0,96,-1,(0,-1,0),uncut=(NAMES[4],))
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0180.step')
