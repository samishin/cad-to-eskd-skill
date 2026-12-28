import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def validate_authority(path=ROOT/'requirements.json'):
 if sha(path)!='9840b2246f173c9a22f3d60125ef171645dd8e0df22f979bca5d97e8208c7aeb':raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(Path(path).read_text())
def box(a,b,c,d,e,f):return cq.Solid.makeBox(d-a,e-b,f-c,V(a,b,c))
def cyl(r,l,p=(0,0,0)):return cq.Solid.makeCylinder(r,l,V(*p))
def components(m=None):
 base=box(0,0,0,140+(1 if m=='base_length' else 0),80,12)
 for x,y,r in [(18,20,4),(32,23,2),(85,20,4),(71,17,2),(110,51,4),(107,65,2),(8,72,4),(132,8,4)]:
  if m=='base_hole_shift' and x==32:x+=.6
  base=base.cut(cyl(r,14,(x,y,-1)))
 support=box(-15,-10,0,15,10,6 if m!='plate_height' else 7)
 for x,y,r in [(-7,0,4),(7,3,2)]:
  if m=='support_hole_shift' and r==2:y+=.5
  support=support.cut(cyl(r,9,(x,y,-1)))
 connector=box(-16,-20,0,16,20,5).fuse(box(-13,-18,5,13,18,16+(1 if m=='connector_height' else 0)))
 for x,y,r in [(0,-7,4),(-3,7,2)]:
  if m=='connector_hole_wrong' and r==2:x+=.8
  connector=connector.cut(cyl(r,18,(x,y,-1)))
 return tuple(q.clean() for q in (base,support,connector))
def loc(x,y,z,a=0):return cq.Location(V(x,y,z),V(0,0,1),a)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 base,support,connector=components(m);root=cq.Assembly(name='SPURV_0321');sub=cq.Assembly(name='RAISED_DEF')
 # Same exact shape reference globally, including a different parent; no geometric deduplication.
 if m!='missing_nested':sub.add(components()[1] if m=='split_definition' else support,loc=loc(0,0,16+(1 if m=='nested_shift' else 0),0 if m=='nested_rotation' else 90),name='S1_SUPPORT_3')
 if m!='missing_connector':sub.add(connector,name='S2_CONNECTOR')
 root.add(base,name='P2_BASE')
 root.add(support,loc=loc(25,20,12),name='P3_SUPPORT_2' if m=='swap_names' else 'P3_SUPPORT_1')
 if m!='missing_direct':root.add(support,loc=loc(78+.6 if m=='direct_shift' else 78,20,12,0 if m=='direct_rotation' else 180),name='P3_SUPPORT_1' if m=='swap_names' else 'P3_SUPPORT_2')
 if m=='flatten_sub':
  for n in sub.children:root.add(n.obj,loc=loc(110,58,12)*n.loc,name=n.name)
 else:root.add(sub,loc=loc(110,58+.7 if m=='group_shift' else 58,12),name='P1_RAISED')
 root.save(str(path),exportType='STEP',mode='default');name_parent_occurrences(path)
 return root
def name_parent_occurrences(path):
 # Only own generated parent NAUO with exact known product definition name.
 import re
 p=Path(path);s=p.read_text();names={int(i):n for i,n in re.findall(r"#(\d+) = PRODUCT\('([^']+)','[^']*',''",s)}
 forms={int(i):int(j) for i,j in re.findall(r"#(\d+) = PRODUCT_DEFINITION_FORMATION\('','',#(\d+)\)",s)}
 defs={int(i):int(j) for i,j in re.findall(r"#(\d+) = PRODUCT_DEFINITION\('design','',#(\d+),#\d+\)",s)}
 pat=r"(NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*',)''(,'',#\d+,#(\d+),\$\))"
 def fill(m):
  name=names[forms[defs[int(m[3])]]];assert name=='P1_RAISED';return m[1]+"'"+name+"'"+m[2]
 p.write_text(re.sub(pat,fill,s))
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};groups={}
 def walk(n,world,p):
  full=world*n.loc;addr='/'.join(p+[n.name])
  if n.children:
   assert n.obj is None;groups[addr]=[c.name for c in n.children]
   for c in n.children:walk(c,full,p+[n.name])
  else:
   assert n.obj is not None and addr not in d;d[addr]=n.obj.moved(full)
 for c in a.children:walk(c,a.loc,[])
 return a,d,groups
def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-30.,-30.,-10.];high=[170.,110.,80.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 bb=box(*low,*high)
 for addr,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  if lo+1e-6<coord<hi-1e-6:sec[addr]=cut_projection(s,axis,coord,observer,xdir)
  rs=s.intersect(bb).clean()
  if rs.Solids():remain.extend(rs.Solids())
 assert remain and sec
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,20,-1,(1,0,0)),full_cut(d,0,110,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0321.step')
