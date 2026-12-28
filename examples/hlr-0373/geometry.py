import math,hashlib,json,re
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='743ea156522ac0d6e4ecb50013c1eb14299cf8466a092f1c7bdda7e902bf22ef';R=json.loads((ROOT/'requirements.json').read_text())
IDS=('P1_BASE','P2_MIDDLE','P3_TOP');DEFS=('P1','P2','P3');POSES=((0,0,0),(10,10,6),(5,5,11))
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def box(x,y,z,X,Y,Z):return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def cyl(r,h,x,y,z):return cq.Solid.makeCylinder(r,h,V(x,y,z))
def parts(m=None):
 p1=box(0,0,0,120,70,6)
 if m!='P1_round_missing':p1=p1.cut(cyl(10 if m=='P1_round_d'else 9,7,V(0,0,0).x+60,35,2 if m=='P1_round_blind'else -1))
 if m!='P1_blind_missing':p1=p1.cut(cyl(6,7,89 if m=='P1_blind_shift'else 90,35,-1 if m=='P1_blind_through'else 3))
 p2=box(0,0,0,100,50,5)
 x0=1 if m=='P2_slot_closed'else -1
 if m=='P2_slot_mirror':
  tool=box(38,17,-1,101,33,6).fuse(cyl(8,7,38,25,-1))
 elif m=='P2_slot_square':
  tool=box(-1,17,-1,70,33,6)
 else:
  end=85 if m=='P2_connect_blind'else 62
  tool=box(x0,17,-1,end,33,6).fuse(cyl(8,7,end,25,-1))
 p2=p2.cut(tool)
 if m=='P2_through_top':p2=p2.cut(cyl(4,7,82,25,-1))
 p3=box(0,0,0,110,60,4);cx=53 if m=='P3_ellipse_shift'else 55
 if m!='P3_ellipse_missing':
  if m=='P3_ellipse_circle':tool=cyl(math.sqrt(60),4,cx,30,0)
  else:
   w=cq.Wire.makeEllipse(10,6,V(cx,30,0),V(0,0,1),V(1,0,0));tool=cq.Solid.extrudeLinear(w,[],V(0,0,4))
  p3=p3.cut(tool)
 if m!='P3_round_missing':p3=p3.cut(cyl(4,5,87,30,1 if m=='P3_round_blind'else -1))
 return tuple(p.clean()for p in (p1,p2,p3))
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);ps=parts(m)
 if m=='fused':
  cq.exporters.export(ps[0].fuse(ps[1].translate(V(*POSES[1]))).fuse(ps[2].translate(V(*POSES[2]))).clean(),str(path),exportType='STEP');return
 a=cq.Assembly(name='SPURV_0373_STATIC')
 for i,(name,s)in enumerate(zip(IDS,ps)):
  if m=='missing_top'and i==2:continue
  p=list(POSES[i]);ang=0
  if m=='middle_shift'and i==1:p[0]+=1
  if m=='top_rotate'and i==2:ang=180
  if m=='middle_overlap'and i==1:p[2]-=.5
  if m=='top_gap'and i==2:p[2]+=.5
  a.add(s,loc=cq.Location(V(*p),V(0,0,1),ang),name=name)
 if m=='extra_top':a.add(ps[2],loc=cq.Location(V(5,5,15)),name='P4_EXTRA')
 a.save(str(path),exportType='STEP',mode='default');p=Path(path);s=p.read_text()
 for n,d in zip(IDS,DEFS):
  s,k=re.subn(r"(PRODUCT\()'"+n+r"','"+n+r"'",r"\1'"+d+"','"+d+"'",s);assert k==(0 if m=='missing_top'and n==IDS[2]else 1),(n,k)
 p.write_text(s)
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};assert a.loc.toTuple()[0]==(0.,0.,0.)
 for n in a.children:
  assert not n.children and n.name not in d;d[n.name]=n.obj.moved(n.loc)
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 sec={};sol=[]
 lo=[-5.,-5.,-5.];hi=[125.,75.,20.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 b=box(*lo,*hi)
 for name,s in d.items():
  bb=s.BoundingBox();mn=(bb.xmin,bb.ymin,bb.zmin)[axis];mx=(bb.xmax,bb.ymax,bb.zmax)[axis]
  if mn+1e-8<coord<mx-1e-8:sec[name]=cut_projection(s,axis,coord,observer,xdir)
  sol.extend(s.intersect(b).Solids())
 normal=tuple(observer if i==axis else 0 for i in range(3));return hlr(cq.Compound.makeCompound(sol),normal,xdir),sec
def views(a,d):
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),full_cut(d,1,35,1,(-1,0,0)),full_cut(d,0,60,1,(0,1,0)),full_cut(d,0,92,1,(0,1,0))
def write_details(step,folder=ROOT):
 a,d=read_occurrences(step)
 for i,n in enumerate(IDS,1):cq.exporters.export(d[n].translate(V(*[-x for x in POSES[i-1]])),str(Path(folder)/f'P{i}.step'),exportType='STEP')
def detail_views(s,i):
 y=(35,25,30)[i-1]
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,y,1,(-1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0373.step');write_details(ROOT/'SPURV-0373.step')
