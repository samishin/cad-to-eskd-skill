import math,hashlib,json,re
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='ffa121d86a3880e63196dc80e89277dae9ec4ee4f01248e5f38825d32f9d62d9';R=json.loads((ROOT/'requirements.json').read_text())
IDS=('X_BAR','Y_BAR');DEFS=('P1','P2');POSES=((0,25,0,0),(60,0,0,90));DEF_BY_ID=dict(zip(IDS,DEFS));ROOT_NAME=R['assembly']['root']
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def box(x,y,z,X,Y,Z):return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def cyl(r,h,x,y,z):return cq.Solid.makeCylinder(r,h,V(x,y,z))
def pose(s,p):return s.rotate(V(0,0,0),V(0,0,1),p[3]).translate(V(*p[:3]))
def parts(m=None):
 out=[]
 for i,ln,st,en,z0,z1,hx,rad in[(1,100,40,60,6,12,15,3),(2,70,25,45,0,6,10,4)]:
  if m=='reverse_both' or m==f'P{i}_reverse':z0,z1=6-z0,12-z1+6;z1=z0+6
  if m==f'P{i}_notch_shift':st+=1;en+=1
  if m==f'P{i}_notch_depth':
   if i==1:z0-=1
   else:z1+=1
  s=box(0,0,0,ln+(1 if m==f'P{i}_length'else 0),20,12)
  if m!=f'P{i}_notch_missing':s=s.cut(box(st,0,z0,en,20,z1))
  if m!=f'P{i}_hole_missing':s=s.cut(cyl(rad+(1 if m==f'P{i}_hole_r'else 0),10 if m==f'P{i}_hole_blind'else 12,hx+(5 if m==f'P{i}_hole_shift'else 0),10,0))
  out.append(s.clean())
 return tuple(out)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);ps=parts(m)
 if m=='fused':
  cq.exporters.export(pose(ps[0],POSES[0]).fuse(pose(ps[1],POSES[1])).clean(),str(path),exportType='STEP');return
 a=cq.Assembly(name=ROOT_NAME)
 for i,n in enumerate(IDS):
  if m=='missing_Y'and i==1:continue
  q=list(POSES[i])
  if m=='Y_shift'and i==1:q[1]+=1
  if m=='Y_rotate'and i==1:q[3]=0
  if m=='Y_gap'and i==1:q[2]+=.5
  if m=='Y_overlap'and i==1:q[2]-=.5
  name=IDS[1-i]if m=='swap_names'else n
  a.add(ps[i],loc=cq.Location(V(*q[:3]),V(0,0,1),q[3]),name=name)
 if m=='extra_Y':a.add(ps[1],loc=cq.Location(V(20,0,20)),name='EXTRA')
 a.save(str(path),exportType='STEP',mode='default');p=Path(path);s=p.read_text()
 for n,d in zip(IDS,DEFS):s,k=re.subn(r"(PRODUCT\()'"+n+r"','"+n+r"'",r"\1'"+d+"','"+d+"'",s)
 p.write_text(s)
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};assert a.loc.toTuple()[0]==(0.,0.,0.)
 for n in a.children:
  assert not n.children and n.name not in d;d[n.name]=n.obj.moved(n.loc)
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 sec={};sol=[];lo=[-5.,-5.,-5.];hi=[105.,75.,20.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 b=box(*lo,*hi)
 for name,s in d.items():
  bb=s.BoundingBox();mn=(bb.xmin,bb.ymin,bb.zmin)[axis];mx=(bb.xmax,bb.ymax,bb.zmax)[axis]
  if mn+1e-8<coord<mx-1e-8:sec[name]=cut_projection(s,axis,coord,observer,xdir)
  sol.extend(s.intersect(b).Solids())
 normal=tuple(observer if i==axis else 0 for i in range(3));return hlr(cq.Compound.makeCompound(sol),normal,xdir),sec
def views(a,d):
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),hlr(a.toCompound(),(0,0,-1),(1,0,0)),full_cut(d,1,35,-1,(1,0,0)),full_cut(d,0,50,1,(0,1,0))
def write_details(step,folder=ROOT):
 a,d=read_occurrences(step)
 for i,n in enumerate(IDS):
  q=d[n].translate(V(*[-x for x in POSES[i][:3]])).rotate(V(0,0,0),V(0,0,1),-POSES[i][3]);cq.exporters.export(q,str(Path(folder)/f'P{i+1}.step'),exportType='STEP')
def detail_views(s,i):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,10,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0392.step');write_details(ROOT/'SPURV-0392.step')
