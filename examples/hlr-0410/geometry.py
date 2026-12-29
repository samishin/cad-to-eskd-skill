"""Nonfunctional civilian integral annular flange with internal diametric septum."""
import cadquery as cq,json
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def gross():return cq.Solid.makeCylinder(32,24)
def cyl(r,h,z=0,x=0,y=0):return cq.Solid.makeCylinder(r,h,V(x,y,z))
def box(a,b,c,d,e,f):return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def make_model(path,mut=''):
 s=gross().cut(cyl(12,24))
 if mut=='closed_mouth':s=s.fuse(cyl(12,2))
 if mut!='no_septum':
  z0,z1=(0,24) if mut=='full_length' else (6,14) if mut=='shift_band' else (8,16)
  a,b=( -2,3) if mut=='mirror' else (-2.5,2.5) if mut=='center' else (-3,2)
  core=cyl(12,z1-z0,z0)
  if mut=='full_disk':slab=core
  elif mut=='split_islands':slab=core.intersect(box(a,b,-12,-2,z0,z1)).fuse(core.intersect(box(a,b,2,12,z0,z1)))
  else:slab=core.intersect(box(a,b,-13,13,z0,z1))
  if mut=='rotate':slab=slab.rotate((0,0,0),(0,0,1),90)
  s=s.fuse(slab)
 x1,x2=(-23,22) if mut=='swap_holes' else (22,-23)
 s=s.cut(cyl(3,24,0,x1))
 s=s.cut(cyl(2,24,0,x2) if mut=='blind_through' else cyl(2,5 if mut=='blind_depth' else 4,19 if mut=='blind_depth' else 20,x2))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),
 A=cut_projection(s,1,0,-1,(1,0,0)),B=cut_projection(s,0,0,1,(0,1,0)),C=cut_projection(s,2,4,-1,(1,0,0)),G=cut_projection(s,2,12,1,(1,0,0)),E=cut_projection(s,2,22,1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0410.step')
