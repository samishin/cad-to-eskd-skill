"""Civilian training pulley on shaft, 8 named occurrences and 6 definitions."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());NAMES=['P1_SHAFT','P2_PULLEY','P3_BUSH_L','P4_BUSH_R','P5_SPACER_L','P5_SPACER_R','P6_RING_L','P6_RING_R'];V=cq.Vector;XD=V(1,0,0)
def cyl(r,x0,x1):return cq.Solid.makeCylinder(r,x1-x0,V(x0,0,0),XD)
def ring(od,l):return cyl(od/2,0,l).cut(cyl(10,-1,l+1))
def parts(m=None):
 shaft=cyl(10,0,110 if m!='shaft_short' else 109)
 profile=[(25,15),(25,40),(47,40),(55+(1 if m=='groove_shift' else 0),32),(63,40),(85,40),(85,18),(68,18),(68,12),(40+(1 if m=='seat_shift' else 0),12),(40+(1 if m=='seat_shift' else 0),15),(25,15)]
 pulley=cq.Workplane('XY').polyline(profile[:-1]).close().revolve(360,(0,0),(1,0)).val()
 return [s.clean() for s in (shaft,pulley,ring(30,15),ring(36,17),ring(30,7),ring(34,6))]
def make_model(path,m=None):
 sh,p,bl,br,sp,rg=parts(m);a=cq.Assembly(name='SPURV_0112')
 a.add(sh,name=NAMES[0]);a.add(p,loc=cq.Location(V(1 if m=='pulley_shift' else 0,0,0)),name=NAMES[1]);a.add(bl,loc=cq.Location(V(25,0,0)),name=NAMES[2]);a.add(br,loc=cq.Location(V(68+(1 if m=='bush_shift' else 0),0,0)),name=NAMES[3])
 for i,x in enumerate((18,85)):
  if m=='spacer_missing' and i:continue
  a.add(sp,loc=cq.Location(V(x+(1 if m=='spacer_shift' and i else 0),0,0)),name=NAMES[4+i] if m!='spacer_swap' else NAMES[5-i])
 for i,x in enumerate((12,92)):
  if m=='ring_missing' and i:continue
  a.add(rg,loc=cq.Location(V(x,0,0)),name=NAMES[6+i] if m!='ring_swap' else NAMES[7-i])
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
   v=[-10,-50,-50];ext=[130,110,110]
   if obs==-1:v[axis]=coord;ext[axis]=130
   else:ext[axis]=coord-v[axis]
   rem=ss.intersect(cq.Solid.makeBox(*ext,V(*v))).clean();assert rem.isValid() and rem.Solids();remain.extend(rem.Solids())
  elif (obs==-1 and lo>=coord) or (obs==1 and hi<=coord):remain.append(ss)
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec

def views(a,d):
 whole=a.toCompound();aa,sa=full_cut(d,1,0,-1,(1,0,0),uncut=(NAMES[0],));bb,sb=full_cut(d,0,73,-1,(0,-1,0))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(-1,0,0),(0,-1,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0112.step')
