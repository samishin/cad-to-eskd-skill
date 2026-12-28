"""Civilian machine-fixture educational assembly; five definition types, seven XCAF occurrences."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_ANGLE','P2_CLAMP_L','P3_CLAMP_R','P4_BOLT_L','P4_BOLT_R','P5_BUSH_L','P5_BUSH_R']; V=cq.Vector

def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def parts(m=None):
 base=cq.Solid.makeBox(120,70,10).fuse(cq.Solid.makeBox(120,10,40,V(0,60,10)))
 for x,y in R['base']['mount_xy']:base=base.cut(cyl(3.5,-1,11,x+(1 if m=='mount_shift' else 0),y))
 for x,y in R['axis_xy']:base=base.cut(cyl(4.25,-1,11,x,y+(1 if m=='base_bore_shift' and x==90 else 0)))
 left=cq.Solid.makeBox(26,28,10,V(17,24,18)).cut(cyl(4.25,17,29,30,38))
 right=cq.Solid.makeBox(32,24,10,V(74,26,18)).cut(cq.Solid.makeBox(8,8,12,V(98,42+(1 if m=='notch_shift' else 0),17))).cut(cyl(4.25,17,29,90,38))
 r=13/math.sqrt(3);pts=[(r*math.cos(math.radians(30+i*60)),r*math.sin(math.radians(30+i*60))) for i in range(6)]
 head=cq.Workplane('XY',origin=(0,0,28)).polyline(pts).close().extrude(6).val();bolt=cyl(4,0,28).fuse(head)
 bush=cyl(8,0,8).cut(cyl(4.25,-1,9))
 return [s.clean() for s in (base,left,right,bolt,bush)]
def make_model(path,m=None):
 base,left,right,bolt,bush=parts(m);a=cq.Assembly(name='SPURV_0106')
 a.add(base,name=NAMES[0]);a.add(left,name=NAMES[1]);a.add(right,loc=cq.Location(V(1 if m=='clamp_shift' else 0,0,0)),name=NAMES[2])
 for i,x in enumerate((30,90)):
  if m=='bolt_missing' and i:continue
  a.add(bolt,loc=cq.Location(V(x,38+(1 if m=='bolt_shift' and i else 0),0)),name=NAMES[3+i] if m!='bolt_swap' else NAMES[4-i])
 for i,x in enumerate((30,90)):
  if m=='bush_missing' and i:continue
  a.add(bush,loc=cq.Location(V(x+(1 if m=='bush_shift' and i else 0),38,10)),name=NAMES[5+i] if m!='bush_swap' else NAMES[6-i])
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
   v=[-15,-15,-15];ext=[160,110,100]
   if obs==-1:v[axis]=coord;ext[axis]=160
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec

def views(a,d):
 whole=a.toCompound(); aa,sa=full_cut(d,1,38,-1,(1,0,0),uncut=(NAMES[3],NAMES[4]));bb,sb=full_cut(d,0,90,-1,(0,-1,0),uncut=(NAMES[4],))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0106.step')
