"""Static nonfunctional civil educational three-definition demonstration."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector;NAMES=('P1_BASE','P2_STEPPED_PRISM','P3_OBLIQUE_CYLINDER')
def box(lo,hi):return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo))
def prism_xz(pts,y0,y1):
 w=cq.Wire.makePolygon([V(x,y0,z) for x,z in pts],close=True)
 return cq.Solid.extrudeLinear(w,[],V(0,y1-y0,0))
def prism_yz(pts,x0,x1):
 w=cq.Wire.makePolygon([V(x0,y,z) for y,z in pts],close=True)
 return cq.Solid.extrudeLinear(w,[],V(x1-x0,0,0))
def parts(mut=None):
 p1=box((0,0,0),(120,80,8))
 p=prism_xz([(12,8),(52,8),(52,21 if mut=='P_pad_slope' else 22),(12,12)],10,34)
 q=prism_yz([(46,8),(70,8),(70,21 if mut=='Q_pad_slope' else 22),(46,14)],70,108)
 p1=p1.fuse(p,q)
 for x,y in [(8,72),(112,8)]:p1=p1.cut(cq.Solid.makeCylinder(3,8,V(x,y,0)))
 pp=[(0,0),(28,0 if mut=='P2_flat_bottom' else 7),(28,15.5),(19,19.5 if mut=='P2_top' else 20.5),(12,20.5),(12,16.5),(0,16.5)]
 p2=prism_xz(pp,0,16)
 if mut!='no_P2_bore':p2=p2.cut(cq.Solid.makeCylinder(2.5 if mut!='P2_bore_radius' else 2,16,V(7 if mut=='P2_bore_x' else 6,0,9),V(0,1,0)))
 p3=cq.Solid.makeCylinder(9,19,V(0,0,-5))
 clip=prism_yz([(-20,0 if mut=='P3_flat_bottom' else -20/3),(20,0 if mut=='P3_flat_bottom' else 20/3),(20,14),(-20,14)],-20,20)
 p3=p3.intersect(clip)
 if mut!='no_P3_bore':p3=p3.cut(cq.Solid.makeCylinder(3,19,V(0 if mut=='P3_bore_x' else 2,-1,-5)))
 return p1.clean(),p2.clean(),p3.clean()
def make_model(path,mut=None):
 shapes=parts(mut);root=R['assembly']['root'];a=cq.Assembly(name=root)
 for i,(sh,n,raw) in enumerate(zip(shapes,NAMES,R['assembly']['occurrences'])):
  if mut=='missing_P3' and i==2:continue
  t=list(raw['translation_xyz'])
  if mut=='P2_shift' and i==1:t[0]+=3
  if mut=='P3_shift' and i==2:t[0]+=2
  if mut=='P3_gap' and i==2:t[2]+=1
  ang=90 if mut=='P3_rotate' and i==2 else 0
  if mut=='fused':continue
  a.add(sh,loc=cq.Location(V(*t),V(0,0,1),ang),name=NAMES[(i+1)%3] if mut=='swapped_ids' else n)
 if mut=='fused':
  pp=[sh.translate(V(*raw['translation_xyz'])) for sh,raw in zip(shapes,R['assembly']['occurrences'])]
  cq.exporters.export(pp[0].fuse(*pp[1:]),str(path));return
 if mut=='duplicate_P2':a.add(shapes[1],loc=cq.Location(V(140,0,0)),name='P2_EXTRA')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def full_cut(d,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};lo=[-20.,-20.,-10.];hi=[160.,100.,60.]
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
 'A':full_cut(d,1,22,-1,(1,0,0)),'B':full_cut(d,0,92,1,(0,1,0))}
if __name__=='__main__':make_model(ROOT/'SPURV-0375.step')
