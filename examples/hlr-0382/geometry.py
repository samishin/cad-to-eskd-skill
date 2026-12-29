import math,hashlib,json,re
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='4c2b64fdb2512fa25fd94c9f2cc1fb63d805570c6a7fc1ddac09fe3215cf1023';R=json.loads((ROOT/'requirements.json').read_text())
IDS=('BASE','INSERT_A','INSERT_B');DEFS=('P1','P2');POSES=((0,0,0,0),(18,18,5,0),(90,18,5,90));DEF_BY_ID={'BASE':'P1','INSERT_A':'P2','INSERT_B':'P2'};ROOT_NAME=R['assembly']['root']
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def box(x,y,z,X,Y,Z):return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def cyl(r,h,x,y,z):return cq.Solid.makeCylinder(r,h,V(x,y,z))
def prism(poly,z,h):
 w=cq.Wire.makePolygon([V(x,y,z)for x,y in poly]+[V(*poly[0],z)]);return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def pose(s,p):return s.rotate(V(0,0,0),V(0,0,1),p[3]).translate(V(*p[:3]))
def parts(m=None):
 g=R['geometry'];poly=g['L_definition']['local_polygon_xy'];base=box(0,0,0,121 if m=='base_length'else 120,80,8)
 if m!='base_hole_missing':base=base.cut(cyl(6 if m=='base_hole_r'else 5,7 if m=='base_hole_blind'else 8,61 if m=='base_hole_shift'else 60,55,0))
 for i,p in enumerate(POSES[1:]):
  if m=='missing_pocket_B'and i==1:continue
  q=list(p)
  if m=='pocket_B_rotate'and i==1:q[3]=0
  if m=='pocket_B_shift'and i==1:q[1]+=1
  if m=='pocket_B_depth'and i==1:q[2]=4
  base=base.cut(pose(prism(poly,0,8-q[2]),q))
 insert=prism(poly,0,5 if m!='insert_height'else 6)
 if m!='insert_hole_missing':insert=insert.cut(cyl(2 if m!='insert_hole_r'else 2.5,2 if m!='insert_through'else 5,7 if m=='insert_hole_shift'else 6,5,0 if m=='insert_through'else 3))
 return base.clean(),insert.clean()
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);base,p2=parts(m)
 if m=='fused':
  cq.exporters.export(base.fuse(pose(p2,POSES[1])).fuse(pose(p2,POSES[2])).clean(),str(path),exportType='STEP');return
 a=cq.Assembly(name=ROOT_NAME);a.add(base,name='BASE')
 for i,n in enumerate(IDS[1:],1):
  if m=='missing_B'and i==2:continue
  q=list(POSES[i])
  if m=='B_shift'and i==2:q[1]+=1
  if m=='B_rotate'and i==2:q[3]=0
  if m=='B_gap'and i==2:q[2]+=.5
  if m=='B_overlap'and i==2:q[2]-=.5
  name=IDS[3-i]if m=='swap_names'else n
  o=parts()[1]if m=='split_definition'and i==2 else p2
  a.add(o,loc=cq.Location(V(*q[:3]),V(0,0,1),q[3]),name=name)
 if m=='extra_B':a.add(p2,loc=cq.Location(V(85,65,8)),name='EXTRA')
 a.save(str(path),exportType='STEP',mode='default');p=Path(path);s=p.read_text()
 # Rename only own PRODUCT definition names, leaving occurrence labels unchanged.
 for n,d in [('BASE','P1'),('INSERT_A','P2'),('INSERT_B','P2_DUPLICATE'if m=='split_definition'else'P2')]:
  s,k=re.subn(r"(PRODUCT\()'"+n+r"','"+n+r"'",r"\1'"+d+"','"+d+"'",s)
 p.write_text(s)
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};assert a.loc.toTuple()[0]==(0.,0.,0.)
 for n in a.children:
  assert not n.children and n.name not in d;d[n.name]=n.obj.moved(n.loc)
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 sec={};sol=[];lo=[-5.,-5.,-5.];hi=[125.,85.,20.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 b=box(*lo,*hi)
 for name,s in d.items():
  bb=s.BoundingBox();mn=(bb.xmin,bb.ymin,bb.zmin)[axis];mx=(bb.xmax,bb.ymax,bb.zmax)[axis]
  if mn+1e-8<coord<mx-1e-8:sec[name]=cut_projection(s,axis,coord,observer,xdir)
  sol.extend(s.intersect(b).Solids())
 normal=tuple(observer if i==axis else 0 for i in range(3));return hlr(cq.Compound.makeCompound(sol),normal,xdir),sec
def views(a,d):
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),full_cut(d,0,24,1,(0,1,0)),full_cut(d,1,24,-1,(1,0,0)),full_cut(d,1,55,-1,(1,0,0))
def write_details(step,folder=ROOT):
 a,d=read_occurrences(step)
 for i,n in enumerate(IDS[:2],1):cq.exporters.export(d[n].translate(V(*[-x for x in POSES[i-1][:3]])),str(Path(folder)/f'P{i}.step'),exportType='STEP')
def detail_views(s,i):
 if i==1:return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,24,-1,(1,0,0)),cut_projection(s,0,85,1,(0,1,0))
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,5,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0382.step');write_details(ROOT/'SPURV-0382.step')
