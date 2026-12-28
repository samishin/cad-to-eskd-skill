"""Named civilian dual roller link assembly, nominal only."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_LINK','P2_ROLLER_S','P3_ROLLER_L','P4_SPACER_S','P5_SPACER_L','P6_PIN_S','P7_PIN_L'];V=cq.Vector
POSES=[(0,0,0),(18,27,16),(82,59,19),(18,27,10),(82,59,10),(18,27,0),(82,59,0)]
def zc(d,a,b,x=0,y=0):return cq.Solid.makeCylinder(d/2,b-a,V(x,y,a))
def ring(d,di,h):return zc(d,0,h).cut(zc(di,-1,h+1)).clean()
def parts(m=None):
 poly=[[0,0],[100,49],[100,86],[0,35]] if m=='plate_outline' else R['plate']['xy_polygon']
 plate=cq.Workplane('XY').polyline(poly).close().extrude(10).val()
 for i,(x,y,d) in enumerate(R['plate']['holes']):
  if m=='pivot_missing' and i==2:continue
  plate=plate.cut(zc(d+(1 if m=='plate_wrong_bore' and i==1 else 0),-1,11,x+(1 if m=='plate_axis_shift' and i==0 else 0),y+(1 if m=='pivot_shift' and i==2 else 0)))
 small=ring(30,10.6+(1 if m=='roller_wrong_bore' else 0),14)
 large=ring(38,12.6,18)
 a=ring(16,10.4,6);b=ring(20,12.4+(1 if m=='spacer_wrong_bore' else 0),9)
 pin1=zc(10,0,30).fuse(zc(16,30,34)).clean();pin2=zc(12,0,37).fuse(zc(20,37,41)).clean()
 return [plate.clean(),small,large,a,b,pin1,pin2]
def make_model(path,m=None):
 pp=parts(m);root=cq.Assembly(name='SPURV_0167')
 for i,(sh,n,xyz) in enumerate(zip(pp,NAMES,POSES)):
  if m=='spacer_missing' and i==4:continue
  if m=='swap_spacers' and i in (3,4):sh=pp[7-i]
  if m=='swap_rollers' and i in (1,2):sh=pp[3-i]
  if m=='swap_pins' and i in (5,6):sh=pp[11-i]
  if m=='roller_shift' and i==2:xyz=(82,60,19)
  if m=='spacer_shift' and i==4:xyz=(83,59,10)
  if m=='pin_shift' and i==5:xyz=(18,28,0)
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
   v=[-10,-10,-10];ext=[130,130,80]
   if obs==-1:v[axis]=coord;ext[axis]=130
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 aa,sa=full_cut(d,1,27,1,(-1,0,0),uncut=(NAMES[5],))
 bb,sb=full_cut(d,1,59,-1,(1,0,0),uncut=(NAMES[6],))
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0167.step')
