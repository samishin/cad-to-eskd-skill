"""Civilian static educational display, curved nominal contact only."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector;NAMES=('BASE','SEGMENT')
def box(lo,hi):return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo))
def parts(mut=None):
 p1=box((0,0,0),(100,70,20))
 if mut!='no_trough':p1=p1.cut(cq.Solid.makeCylinder(19 if mut=='trough_radius' else 20,100 if mut!='closed_trough' else 95,V(0,35,30),V(1,0,0)))
 if mut!='no_base_hole':p1=p1.cut(cq.Solid.makeCylinder(3,20,V(10 if mut=='base_hole_shift' else 8,8,0)))
 p2=cq.Solid.makeCylinder(19 if mut=='segment_radius' else 20,55,V(0,35,30),V(1,0,0)).intersect(box((0,0,10),(55,70,23 if mut=='chord_plane' else 24)))
 if mut!='no_blind':p2=p2.cut(cq.Solid.makeCylinder(4,4 if mut not in ('blind_depth','through_hole') else (5 if mut=='blind_depth' else 15),V(32 if mut=='blind_shift' else 30,35,20 if mut not in ('blind_depth','through_hole') else (19 if mut=='blind_depth' else 9))))
 return p1.clean(),p2.clean()
def make_model(path,mut=None):
 shapes=parts(mut);root=R['assembly']['root'];a=cq.Assembly(name=root)
 t=[20,0,0]
 if mut=='segment_shift':t[0]=23
 if mut=='segment_lift':t[2]=1
 if mut=='segment_sink':t[2]=-1
 if mut=='segment_y_shift':t[1]=1
 loc=cq.Location(V(*t),V(0,0,1),90 if mut=='rotate' else 0)
 if mut=='fused':
  cq.exporters.export(shapes[0].fuse(shapes[1].located(loc)),str(path));return
 a.add(shapes[0],name=NAMES[1] if mut=='swapped_ids' else NAMES[0])
 if mut!='missing_segment':a.add(shapes[1],loc=loc,name=NAMES[0] if mut=='swapped_ids' else NAMES[1])
 if mut=='duplicate_segment':a.add(shapes[1],loc=cq.Location(V(140,0,0)),name='EXTRA')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 if not isinstance(d,dict):d={'part':d}
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};lo=[-20.,-20.,-10.];hi=[140.,90.,60.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 box0=box(lo,hi)
 for n,sh in d.items():
  s=sh.Solids()[0];b=s.BoundingBox();p=[b.xmin,b.ymin,b.zmin][axis];q=[b.xmax,b.ymax,b.zmax][axis]
  if p+1e-6<coord<q-1e-6:sec[n]=cut_projection(s,axis,coord,observer,xdir)
  m=s.intersect(box0).clean()
  if m.Solids():remain.extend(m.Solids())
 return hlr(cq.Compound.makeCompound(remain),normal,xdir),sec
def views(a,d):
 return {'F':hlr(a.toCompound(),(0,-1,0),(1,0,0)),'T':hlr(a.toCompound(),(0,0,1),(1,0,0)),
 'A':full_cut(d,0,50,1,(0,1,0)),'B':full_cut(d,1,35,-1,(1,0,0)),'C':full_cut(d,0,8,-1,(0,-1,0))}
def extract_details(step,p1,p2):
 a,d=read_occurrences(step)
 for n,file,raw in zip(NAMES,(p1,p2),R['assembly']['occurrences']):
  s=d[n].Solids()[0].translate(-V(*raw['translation_mm']));cq.exporters.export(s,str(file))
def read_part(path):
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1;return s.Solids()[0]
def part_views(s,k):
 if k=='P1':return {'T':hlr(s,(0,0,1),(1,0,0)),'A':full_cut(s,0,8,1,(0,1,0))}
 return {'T':hlr(s,(0,0,1),(1,0,0)),'A':full_cut(s,0,30,1,(0,1,0)),'B':full_cut(s,1,35,-1,(1,0,0))}
if __name__=='__main__':
 make_model(ROOT/'SPURV-0377.step');extract_details(ROOT/'SPURV-0377.step',ROOT/'P1.step',ROOT/'P2.step')
