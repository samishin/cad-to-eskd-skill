from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parts(mut=None):
 base=cq.Solid.makeBox(100,80,8,V(-50,-40,0))
 for x in (-40,40):
  for y in (-30,30):base=base.cut(cq.Solid.makeCylinder(4+(.3 if mut=='hole_d' else 0),10,V(x+(.5 if mut=='hole_shift' and x>0 and y>0 else 0),y,-1)))
 h=60+(1 if mut=='post_height' else 0);r=18+(.5 if mut=='post_outer' else 0);ri=13+(.5 if mut=='post_inner' else 0)
 post=cq.Solid.makeCylinder(r,h,V(0,0,8)).cut(cq.Solid.makeCylinder(ri,h+2,V(0,0,7)))
 poly=[(26+(1 if mut=='sole_shift' else 0),8),(44+(1 if mut=='sole_shift' else 0),8),(26,38),(14,38),(14,23),(26+(1 if mut=='sole_shift' else 0),23)]
 pts=[V(x,-3,z) for x,z in poly];wire=cq.Wire.makePolygon(pts+[pts[0]]);gus=cq.Solid.extrudeLinear(wire,[],V(0,6+(.5 if mut=='gus_width' else 0),0));gus=gus.cut(cq.Solid.makeCylinder(18+(1 if mut=='trim_gap' else 0),40,V(0,0,5)))
 if mut=='mirror_gus':gus=gus.mirror('YZ')
 return [s.clean() for s in (base,post,gus)]
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0265');p=parts(mut)
 for i,(name,s) in enumerate(zip(('P1_BASE','P2_POST','P3_GUSSET'),p)):
  if mut=='missing_gus' and i==2:continue
  if i==1 and mut=='post_shift':s=s.translate(V(.5,0,0))
  if i==1 and mut=='post_lift':s=s.translate(V(0,0,.5))
  if i==2 and mut=='gus_y_shift':s=s.translate(V(0,.5,0))
  if i==2 and mut=='gus_lift':s=s.translate(V(0,0,.5))
  a.add(s,name='P3_GUSSET' if mut=='swapped_names' and i==1 else ('P2_POST' if mut=='swapped_names' and i==2 else name))
 if mut=='extra_bead':a.add(cq.Solid.makeCylinder(20,.5,V(0,0,8)).cut(cq.Solid.makeCylinder(18,1,V(0,0,7.9))),name='WELD_FAKE')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d,'unexpected nested/duplicate XCAF occurrence';d[c.name]=c.toCompound()
 return a,d
def full_cut(d):
 sec={};rem=[];box=cq.Solid.makeBox(120,50,80,V(-60,0,-5))
 for n,sh in d.items():
  s=sh.Solids()[0];sec[n]=cut_projection(s,1,0,-1,(1,0,0));q=s.intersect(box).clean();rem.extend(q.Solids())
 return hlr(cq.Compound.makeCompound(rem),(0,-1,0),(1,0,0)),sec
def views(a,d):return hlr(a.toCompound(),(0,-1,0),(1,0,0)),hlr(a.toCompound(),(0,0,1),(1,0,0)),full_cut(d)
if __name__=='__main__':make_model(ROOT/'SPURV-0265.step')
