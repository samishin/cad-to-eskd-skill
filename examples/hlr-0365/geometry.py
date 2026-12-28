"""Civilian furniture educational two static states. No kinematics, holding or loading."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector;NAMES=('P1_BASE','P2_BRACKET')
def box(lo,hi):return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo))
def capsule(x0,x1,y,r,z0,z1):
 s=box((x0,y-r,z0),(x1,y+r,z1))
 for x in (x0,x1):s=s.fuse(cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0)))
 return s.clean()
def parts(mut=None):
 base=box((0,0,0),(140,70,8))
 if mut=='S1_rect':s1=box((25,20,-1),(110,30,9))
 else:s1=capsule(30,105,25,4.5 if mut=='S1_radius' else 5,2 if mut=='S1_blind' else -1,9)
 s2=box((42,46+(2 if mut=='S2_shift' else 0),-1),(141 if mut=='S2_open' else 120,52+(2 if mut=='S2_shift' else 0),9))
 base=base.cut(s1).cut(s2)
 for x,y in ((12,12),(128,12),(12,58),(128,58)):base=base.cut(cq.Solid.makeCylinder(3,10,V(x,y,-1)))
 foot=box((-8,-10,0),(30,30,5));upright=box((-8,25,5),(30,30,17));t1=capsule(0,18,0,3.8 if mut=='T1_radius' else 4,-6,0)
 t2=box((12,22+(1 if mut=='T2_shift' else 0),-6),(22,26+(1 if mut=='T2_shift' else 0),0))
 br=foot.fuse(upright).fuse(t1)
 if mut!='missing_T2':br=br.fuse(t2)
 if mut=='join_tongues':br=br.fuse(box((12,3,-6),(16,23,0)))
 return base.clean(),br.clean()
def make_model(path,state='A',mut=None):
 base,br=parts(mut)
 st=R['assembly_states'][state];root=R['assembly_states']['A']['root'] if mut=='root_A' else st['root']
 a=cq.Assembly(name=root)
 x,y,z=st['occurrences'][1]['translation_xyz']
 if mut=='x24':x=24
 if mut=='x110':x=110
 if mut=='y3':y+=3
 if mut=='zminus1':z-=1
 if mut=='clone_A':x=40
 loc=cq.Location(V(x,y,z),V(0,0,1),90 if mut=='rotate' else 0)
 if mut=='fused':
  cq.exporters.export(base.fuse(br.located(loc)),str(path));return
 a.add(base,name=NAMES[1] if mut=='swapped_ids' else NAMES[0])
 if mut!='missing_bracket':a.add(br,loc=loc,name=NAMES[0] if mut=='swapped_ids' else NAMES[1])
 if mut=='duplicate_bracket':a.add(br,loc=cq.Location(V(160,25,8)),name='P3_EXTRA')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 if not isinstance(d,dict):d={'part':d}
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};lo=[-20.,-20.,-20.];hi=[160.,90.,40.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 box0=cq.Solid.makeBox(*(hi[k]-lo[k] for k in range(3)),V(*lo))
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();p=[b.xmin,b.ymin,b.zmin][axis];q=[b.xmax,b.ymax,b.zmax][axis]
  if p+1e-6<coord<q-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
  m=s.intersect(box0).clean()
  if m.Solids():remain.extend(m.Solids())
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d,b,e):
 return hlr(a.toCompound(),(0,0,1),(1,0,0)),hlr(b.toCompound(),(0,0,1),(1,0,0)),full_cut(d,0,58,1,(0,1,0)),full_cut(e,0,93,1,(0,1,0))
def extract_details(step,alternate,p1,p2):
 a,d=read_occurrences(step);b,e=read_occurrences(alternate)
 for n,file,ta,tb in [(NAMES[0],p1,V(0,0,0),V(0,0,0)),(NAMES[1],p2,V(40,25,8),V(75,25,8))]:
  sa=d[n].Solids()[0].translate(-ta);sb=e[n].Solids()[0].translate(-tb)
  assert sa.cut(sb).Volume()<1e-6 and sb.cut(sa).Volume()<1e-6
  cq.exporters.export(sa,str(file))
def read_part(path):
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1;return s.Solids()[0]
def p1_views(s):
 return hlr(s,(0,0,1),(1,0,0)),full_cut(s,1,25,-1,(1,0,0)),full_cut(s,1,49,-1,(1,0,0))
def p2_views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),full_cut(s,0,18,1,(0,1,0))
if __name__=='__main__':
 make_model(ROOT/'SPURV-0365.step','A');make_model(ROOT/'alternate-B.step','B')
 extract_details(ROOT/'SPURV-0365.step',ROOT/'alternate-B.step',ROOT/'P1.step',ROOT/'P2.step')
