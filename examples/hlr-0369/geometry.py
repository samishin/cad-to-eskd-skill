"""Actual civil educational static desk-organizer geometry only."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector;NAMES=('P1_BASE','P2_RECT_INSERT','P3_D_INSERT')
def box(lo,hi):return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo))
def poly(pts,z0,z1):
 w=cq.Wire.makePolygon([V(x,y,z0) for x,y in pts],close=True)
 return cq.Solid.extrudeLinear(w,[],V(0,0,z1-z0))
def dsolid(cx,cy,r,left,z0,z1,mirror=False):
 cyl=cq.Solid.makeCylinder(r,z1-z0,V(cx,cy,z0))
 return cyl.intersect(box((cx-r-1 if mirror else left,cy-r-1,z0),(2*cx-left if mirror else cx+r+1,cy+r+1,z1))).clean()
def parts(mut=None):
 p1=box((0,0,0),(120,76,14))
 a=[(12,14),(54,14),(54,36),(48,42),(12,42)]
 if mut=='A_rectangle':a=[(12,14),(54,14),(54,42),(12,42)]
 if mut=='A_mirror':a=[(12,14),(54,14),(54,42),(18,42),(12,36)]
 p1=p1.cut(poly(a,7 if mut=='A_floor' else 8,14))
 p1=p1.cut(cq.Solid.makeCylinder(18,5,V(86,38,9)) if mut=='B_circle' else dsolid(86,38,18,76,8 if mut=='B_floor' else 9,14,mut=='B_mirror'))
 for x,y in ((8,60),(112,62)):p1=p1.cut(cq.Solid.makeCylinder(3,14,V(x,y,0)))
 if mut=='P1_bore':p1=p1.cut(cq.Solid.makeCylinder(5,14,V(89,38,0)))
 p2=box((0,0,0),(36,22,12))
 for x,y,r in ((10,6,3),(28,9,4)):
  if mut=='notches_swap':y,r=(9,4) if x==10 else (6,3)
  z=0 if mut=='notches_through' else 7
  tool=box((x-r,1 if mut=='notches_closed' else 0,z),(x+r,y,12)).fuse(cq.Solid.makeCylinder(r,12-z,V(x,y,z))).clean()
  p2=p2.cut(tool)
 p3=dsolid(0,0,15,-9,0,15).cut(cq.Solid.makeCylinder(5,15,V(0 if mut=='bore_concentric' else 3,0,0)))
 return p1.clean(),p2.clean(),p3.clean()
def make_model(path,mut=None):
 shapes=parts(mut);root=R['assembly']['root'];a=cq.Assembly(name=root)
 for i,(sh,n,raw) in enumerate(zip(shapes,NAMES,R['assembly']['occurrences'])):
  if mut=='missing_P3' and i==2:continue
  t=list(raw['translation_xyz'])
  if mut=='P2_shift' and i==1:t[:2]=[18,20]
  if mut=='P2_gap' and i==1:t[2]+=1
  ang=180 if mut=='P3_rotate' and i==2 else 0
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
 if not isinstance(d,dict):d={'part':d}
 normal=tuple(observer if k==axis else 0 for k in range(3));remain=[];sec={};lo=[-40.,-40.,-10.];hi=[160.,100.,40.]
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
 'A':full_cut(d,1,38,1,(-1,0,0)),'B':full_cut(d,0,24,1,(0,1,0)),'C':full_cut(d,0,42,1,(0,1,0))}
def extract_details(step,p1,p2,p3):
 a,d=read_occurrences(step)
 for n,file,raw in zip(NAMES,(p1,p2,p3),R['assembly']['occurrences']):
  s=d[n].Solids()[0].translate(-V(*raw['translation_xyz']));cq.exporters.export(s,str(file))
def read_part(path):
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1;return s.Solids()[0]
def part_views(s,k):
 if k=='P1':return {'T':hlr(s,(0,0,1),(1,0,0)),'A':full_cut(s,1,38,1,(-1,0,0)),'B':full_cut(s,1,60,1,(-1,0,0))}
 if k=='P2':return {'T':hlr(s,(0,0,1),(1,0,0)),'A':full_cut(s,0,10,1,(0,1,0)),'B':full_cut(s,0,28,1,(0,1,0))}
 return {'T':hlr(s,(0,0,1),(1,0,0)),'A':full_cut(s,1,0,1,(-1,0,0))}
if __name__=='__main__':
 make_model(ROOT/'SPURV-0369.step');extract_details(ROOT/'SPURV-0369.step',ROOT/'P1.step',ROOT/'P2.step',ROOT/'P3.step')
