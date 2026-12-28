import math,json,hashlib
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def box(a,b,c,d,e,f):return cq.Solid.makeBox(d-a,e-b,f-c,V(a,b,c))
def cyl(r,l,p=(0,0,0),d=(0,0,1)):return cq.Solid.makeCylinder(r,l,V(*p),V(*d))
def ring(ro,ri,l,p=(0,0,0)):return cyl(ro,l,p).cut(cyl(ri,l,p))
def components(m=None):
 base=box(0,0,0,140+(1 if m=='base_length' else 0),80,14)
 for x,y,r in [(32,25,6),(100,55,8),(20,25,2),(44,25,2),(85,55,2.5),(115,55,2.5),(10,70,4),(130,10,4)]:
  if m=='base_hole_shift' and x==20:x+=.6
  base=base.cut(cyl(r,16,(x,y,-1)))
 # A: flanged guide and cross-drilled round pin, cylindrical keeper above guide.
 ga=ring(16,6,5,(0,0,14)).fuse(ring(8.5,6,13,(0,0,19)))
 for x in (-12,12):ga=ga.cut(cyl(2,7,(x,0,13)))
 pa=cyl(6,38).fuse(cyl(10,5,(0,0,38))).cut(cyl(2,16,(-8,0,35+(1 if m=='A_hole_height' else 0)),(1,0,0)))
 ka=cyl(2,26,(-13,0,35),(1,0,0)).fuse(cyl(3.2,3,(-16,0,35),(1,0,0)))
 fa=cyl(2,19).fuse(cyl(3,3,(0,0,19)))
 # B: angular carrier, pin with actual transverse square passage; rectangular keeper.
 gb=box(-19,-14,14,19,14,34).cut(cyl(8,22,(0,0,13)))
 for x in (-15,15):gb=gb.cut(cyl(2.5,22,(x,0,13)))
 pb=cyl(8,40).fuse(box(-13,-11,40,13,11,46)).cut(box(-3,-10,34,3,10,40))
 if m=='B_slot_width':pb=cyl(8,40).fuse(box(-13,-11,40,13,11,46)).cut(box(-3.3,-10,34,3.3,10,40))
 kb=box(-3,-13,34,3,13,40).fuse(box(-5,-17,34,5,-13,41))
 fb=cyl(2.5,34).fuse(cyl(4,4,(0,0,34)))
 return [q.clean() for q in (base,ga,pa,ka,fa,gb,pb,kb,fb)]
def make_model(path,m=None):
 base,ga,pa,ka,fa,gb,pb,kb,fb=components(m)
 a=cq.Assembly(name='STOP_A_DEF');b=cq.Assembly(name='STOP_B_DEF');root=cq.Assembly(name='SPURV_0303')
 a.add(ga,name='A1_GUIDE');a.add(pa,name='A2_PIN');
 if m!='A_keeper_missing':a.add(ka,loc=cq.Location(V(0,0,.4 if m=='A_keeper_shift' else 0)),name='A3_ROUND_KEEPER')
 for i,x in enumerate((-12,12),1):
  if m=='A_fastener_missing' and i==2:continue
  a.add(components()[4] if m=='A_separate_definition' and i==2 else fa,loc=cq.Location(V(x+.5 if m=='A_fastener_shift' and i==2 else x,0,0)),name='A4_FIX_'+str(i if m!='A_swap_names' else 3-i))
 b.add(gb,name='B1_CARRIER');b.add(pb,name='B2_PIN');b.add(kb,loc=cq.Location(V(.3 if m=='B_keeper_shift' else 0,0,0)),name='B3_RECT_KEEPER')
 for i,x in enumerate((-15,15),1):b.add(fb,loc=cq.Location(V(x,0,0)),name='B4_FIX_'+str(i))
 if m=='flatten_A':
  for n in a.children:root.add(n.obj,loc=cq.Location(V(32,25,0))*n.loc,name=n.name)
 else:root.add(a,loc=cq.Location(V(32+.5 if m=='A_group_shift' else 32,25,0)),name='P1_STOP_A')
 root.add(b,loc=cq.Location(V(100,55+.5 if m=='B_group_shift' else 55,0)),name='P2_STOP_B');root.add(base,name='P3_BASE')
 root.save(str(path),exportType='STEP',mode='default');name_parent_occurrences(path);return root

def name_parent_occurrences(path):
 # CadQuery STEP writer preserves leaf occurrence labels but emits empty names for nested groups.
 # Fill ONLY our authored, known parent usage names by the actual product-definition chain.
 # Do not change any geometry, transforms, representation, or arbitrary source files.
 import re
 p=Path(path);s=p.read_text();names={int(i):n for i,n in re.findall(r"#(\d+) = PRODUCT\('([^']+)','[^']*',''",s)}
 forms={int(i):int(j) for i,j in re.findall(r"#(\d+) = PRODUCT_DEFINITION_FORMATION\('','',#(\d+)\)",s)}
 defs={int(i):int(j) for i,j in re.findall(r"#(\d+) = PRODUCT_DEFINITION\('design','',#(\d+),#\d+\)",s)}
 pat=r"(NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*',)''(,'',#\d+,#(\d+),\$\))"
 def fill(m):
  n=names[forms[defs[int(m[3])]]];assert n in ('P1_STOP_A','P2_STOP_B');return m[1]+"'"+n+"'"+m[2]
 s2=re.sub(pat,fill,s);p.write_text(s2)

def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};groups={}
 def walk(n,world,p):
  full=world*n.loc;addr='/'.join(p+[n.name]);
  if n.children:
   assert n.obj is None;groups[addr]=[c.name for c in n.children]
   for c in n.children:walk(c,full,p+[n.name])
  else:
   assert n.obj is not None and addr not in d
   d[addr]=n.obj.moved(full)
 # root loc may be non-identity; check full address and transform independent from native XCAF.
 for c in a.children:walk(c,a.loc,[])
 return a,d,groups

def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};low=[-30.,-30.,-10.];high=[170.,110.,80.]
 if observer==1:high[axis]=coord
 else:low[axis]=coord
 bb=cq.Solid.makeBox(*(high[k]-low[k] for k in range(3)),V(*low))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin][axis];hi=[b.xmax,b.ymax,b.zmax][axis]
  if lo+1e-6<coord<hi-1e-6:
   sec[n]=cut_projection(s,axis,coord,observer,xdir)
   # Longitudinal solid pin/key/fastener convention of GOST 2.305 §9.6.
   k=n.split('/')[-1]
   if ('_PIN' in k or '_KEEPER' in k or '_FIX_' in k):
    sec[n]['uncut_longitudinal']=True;remain.append(s);continue
  rs=s.intersect(bb).clean()
  if rs.Solids():remain.extend(rs.Solids())
 assert remain and sec
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec

def views(a,d):
 whole=a.toCompound();return hlr(whole,(0,-1,0),(1,0,0)),hlr(whole,(0,0,1),(1,0,0)),full_cut(d,1,25,-1,(1,0,0)),full_cut(d,0,100,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0303.step')
