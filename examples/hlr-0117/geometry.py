"""Civilian training stepped sliding carriage with nested assembly and identical instances."""
from pathlib import Path
import math,json,sys,re
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text()); NAMES=['P2_GUIDE','P1_UNIT','P3_STOP_L','P3_STOP_R'];CHILD=['BODY','INSERT_L','INSERT_R','PIN_L','PIN_R']; V=cq.Vector

def cyl(r,z0,z1,x=0,y=0):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def parts(m=None):
 guide=cq.Solid.makeBox(120,64,8).fuse(cq.Solid.makeBox(120,10,16,V(0,0,8))).fuse(cq.Solid.makeBox(120,10,10,V(0,54,8)))
 for x,y in R['guide']['mount_xy']:guide=guide.cut(cyl(3,-1,9,x+(1 if m=='mount_shift' else 0),y))
 body=cq.Solid.makeBox(60,40,10,V(30,12,18)).fuse(cq.Solid.makeBox(60,28,8,V(30,18,10)))
 for x,y in R['carriage']['pin_xy']:body=body.cut(cyl(2.25,9,29,x,y+(1 if m=='body_bore_shift' and x==70 else 0)))
 left=cq.Solid.makeBox(50,8,2,V(35,20,8)).cut(cyl(2.25,7,11,50,24))
 right=cq.Solid.makeBox(40,8,2,V(40,36,8)).cut(cq.Solid.makeBox(4,2,4,V(76,42+(1 if m=='notch_shift' else 0),7))).cut(cyl(2.25,7,11,70,40))
 pin=cyl(2,8,28).fuse(cyl(4,28,32));stop=cq.Solid.makeBox(8,24,8)
 return [s.clean() for s in (guide,body,left,right,pin,stop)]
def make_model(path,m=None):
 guide,body,left,right,pin,stop=parts(m);root=cq.Assembly(name='SPURV_0117');unit=cq.Assembly(name='P1_UNIT')
 root.add(guide,name=NAMES[0]);unit.add(body,name=CHILD[0]);unit.add(left,name=CHILD[1]);unit.add(right,loc=cq.Location(V(1 if m=='insert_shift' else 0,0,0)),name=CHILD[2]);
 for i,(x,y) in enumerate(((50,24),(70,40))):
  if m=='pin_missing' and i:continue
  unit.add(pin,loc=cq.Location(V(x,y+(1 if m=='pin_shift' and i else 0),0)),name=CHILD[3+i] if m!='pin_swap' else CHILD[4-i])
 root.add(unit,loc=cq.Location(V(1 if m=='unit_shift' else 0,0,0)),name=NAMES[1])
 for i,x in enumerate((5,107)):
  if m=='stop_missing' and i:continue
  root.add(stop,loc=cq.Location(V(x+(1 if m=='stop_shift' and i else 0),20,8)),name=NAMES[2+i] if m!='stop_swap' else NAMES[3-i])
 root.save(str(path),exportType='STEP',mode='default')
 # CadQuery export leaves the nested NAUO name blank. For this authored fixture only,
 # insert our explicit author-confirmed occurrence name, verifying the referenced product
 # definition. Never mutate arbitrary imported STEP or infer a missing user-provided name.
 if m!='unit_name_missing':
  text=Path(path).read_text();prod=re.findall(r"#(\d+)\s*=\s*PRODUCT\('P1_UNIT','P1_UNIT',",text);assert len(prod)==1
  form=re.findall(r"#(\d+)\s*=\s*PRODUCT_DEFINITION_FORMATION\('','',#"+prod[0]+r"\);",text);assert len(form)==1
  definition=re.findall(r"#(\d+)\s*=\s*PRODUCT_DEFINITION\('design','',#"+form[0]+r",#\d+\);",text);assert len(definition)==1
  pattern=r"(NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']+'),'',('',#\d+,#"+definition[0]+r",\$\))"
  text,n=re.subn(pattern,r"\1,'P1_UNIT',\2",text);assert n==1,'authored unit name insertion precondition';Path(path).write_text(text)
 return root

def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};top={}
 for c in a.children:
  assert c.name not in top,'duplicate immediate occurrence';top[c.name]=c
  if c.name==NAMES[1]:
   assert c.children and not c.obj,'expected nested carrier assembly'
   for e in c.children:
    assert not e.children;key=c.name+'/'+e.name;assert key not in d
    d[key]=e.toCompound().moved(c.loc)
  else:assert not c.children;d[c.name]=c.toCompound()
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
 whole=a.toCompound(); aa,sa=full_cut(d,1,24,-1,(1,0,0),uncut=('P1_UNIT/PIN_L',));bb,sb=full_cut(d,0,70,-1,(0,-1,0),uncut=('P1_UNIT/PIN_R',))
 return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),aa,bb,sa,sb
if __name__=='__main__':make_model(ROOT/'SPURV-0117.step')
