import json,hashlib,math,re
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
IDS=('O1_BASE','O2_STOP','O3_PIN');DEFS=('D1_BASE','D2_STOP','D3_PIN')
def validate_authority(path=ROOT/'requirements.json'):
 if sha(path)!='b43c0fe892d5f877dc56f38aa784b280cd8e13e05c12e97fd5b58a8e2fd867e6':raise ValueError('raw authority mismatch; manual')
 return R
def box(a,b,c,d,e,f):return cq.Solid.makeBox(d-a,e-b,f-c,V(a,b,c))
def cyl(r,l,x=0,y=0,z=0):return cq.Solid.makeCylinder(r,l,V(x,y,z))
def components(m=None):
 base=box(0,0,0,160,70,10)
 for x in (24,94):
  dx=.5 if m=='base_key_shift' and x==94 else 0
  base=base.cut(box(x+8+dx,26,6+(1 if m=='key_depth' and x==24 else 0),x+16+dx,32,11)).cut(cyl(4,12,x+26,43+(.5 if m=='base_bore_shift' and x==94 else 0),-1))
 stop=box(0,0,0,42,34,12).fuse(box(35,0,12,42,34,32)).fuse(box(8,8,-4+(1 if m=='stop_key_short' else 0),16,14,0)).cut(cyl(4,14,26,25+(.5 if m=='stop_bore_shift' else 0),-1))
 pin=cyl(4,22+(1 if m=='pin_long' else 0)).fuse(cyl(7,3,z=22+(1 if m=='pin_long' else 0)))
 return tuple(s.clean() for s in (base,stop,pin))
def make_model(path,state='A',m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);root=cq.Assembly(name='SPURV_0348');parts=components(m);poses=R['state_contract']['transforms_world_mm'][state]
 for i,(name,s) in enumerate(zip(IDS,parts)):
  if m=='missing_pin' and i==2:continue
  xyz=list(poses[name]);a=0
  if m=='stop_shift' and i==1:xyz[0]+=1
  if m=='pin_shift' and i==2:xyz[0]+=1
  if m=='stop_rotate' and i==1:a=180
  if m=='base_shift' and i==0:xyz[1]+=1
  root.add(s,loc=cq.Location(V(*xyz),V(0,0,1),a),name=name)
 if m=='extra_stop':root.add(parts[1],loc=cq.Location(V(94,18,10)),name='O4_EXTRA')
 root.save(str(path),exportType='STEP',mode='default')
 # controlled definition renaming after actual generated STEP, occurrence names preserved.
 p=Path(path);s=p.read_text()
 for n,d in zip(IDS,DEFS):
  pat=r"(PRODUCT\()'"+n+r"','"+n+r"'";s,k=re.subn(pat,r"\1'"+d+"','"+d+"'",s);assert k==(0 if m=='missing_pin' and n=='O3_PIN' else 1),(n,k)
 p.write_text(s)
 return root
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={};assert a.loc.toTuple()[0]==(0.,0.,0.)
 for n in a.children:
  assert not n.children and n.name not in d;d[n.name]=n.obj.moved(n.loc)
 return a,d
def full_cut(d,coord):
 # y=coord, viewed from -Y, retain rear half, true actual individual sections.
 sec={};sol=[];b=box(-1,coord,-1,161,71,43)
 for name,s in d.items():
  bb=s.BoundingBox()
  if bb.ymin+1e-8<coord<bb.ymax-1e-8:sec[name]=cut_projection(s,1,coord,-1,(1,0,0))
  sol.extend(s.intersect(b).Solids())
 return hlr(cq.Compound.makeCompound(sol),(0,-1,0),(1,0,0)),sec
def views(a,d,b,e):
 return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),full_cut(d,43),full_cut(d,29),hlr(b.toCompound(),(0,0,1),(1,0,0))
if __name__=='__main__':
 make_model(ROOT/'SPURV-0348.step');make_model(ROOT/'alternate-B.step','B')
