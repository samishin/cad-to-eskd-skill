"""Civilian static educational display, full inclined nominal planar contact only."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector;NAMES=('LEFT','RIGHT')
def box(lo,hi):return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo))
def prism(verts):
 return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,0,z) for x,z in verts],close=True),[],V(0,60,0)).clean()
def parts(mut=None):
 lo,hi=(47.5,42.5) if mut=='seam_reverse' else (42.5,47.5)
 p1=prism([(0,0),(lo,0),(hi,20),(0,20)])
 p2=prism([(lo,0),(100,0),(100,20),(hi,20)])
 if mut!='no_left_hole':p1=p1.cut(cq.Solid.makeCylinder(4,7 if mut=='left_depth' else 20 if mut=='left_through' else 6,V(22 if mut=='left_shift' else 20,20,13 if mut=='left_depth' else 0 if mut=='left_through' else 14)))
 if mut!='no_right_hole':p2=p2.cut(cq.Solid.makeCylinder(4,11 if mut=='right_depth' else 60 if mut=='right_through' else 10,V(89 if mut=='right_depth' else 40 if mut=='right_through' else 90,47 if mut=='right_shift' else 45,10),V(1,0,0)))
 return p1.clean(),p2.clean()
def make_model(path,mut=None):
 shapes=parts(mut);a=cq.Assembly(name=R['assembly']['root'])
 t=(1,0,0) if mut=='seam_gap' else (-1,0,0) if mut=='seam_overlap' else (0,1,0) if mut=='right_y_shift' else (0,0,0)
 loc=cq.Location(V(*t),V(0,0,1),90 if mut=='rotate' else 0)
 if mut=='fused':cq.exporters.export(shapes[0].fuse(shapes[1]),str(path));return
 a.add(shapes[0],name=NAMES[1] if mut=='swapped_ids' else NAMES[0])
 if mut!='missing_right':a.add(shapes[1],loc=loc,name=NAMES[0] if mut=='swapped_ids' else NAMES[1])
 if mut=='duplicate_right':a.add(shapes[1],loc=cq.Location(V(140,0,0)),name='EXTRA')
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
 'A':full_cut(d,1,20,-1,(1,0,0)),'B':full_cut(d,1,45,-1,(1,0,0))}
def extract_details(step,p1,p2):
 a,d=read_occurrences(step)
 for n,file in zip(NAMES,(p1,p2)):cq.exporters.export(d[n].Solids()[0],str(file))
def read_part(path):
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1;return s.Solids()[0]
def part_views(s,k):
 g={'F':hlr(s,(0,-1,0),(1,0,0)),'T':hlr(s,(0,0,1),(1,0,0)),'A':full_cut(s,1,20 if k=='P1' else 45,-1,(1,0,0))}
 if k=='P2':g['E']=hlr(s,(1,0,0),(0,1,0))
 return g
if __name__=='__main__':
 make_model(ROOT/'SPURV-0387.step');extract_details(ROOT/'SPURV-0387.step',ROOT/'P1.step',ROOT/'P2.step')
