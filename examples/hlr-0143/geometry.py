from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def cyl(r,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,cq.Vector(0,0,z0))
def slot(a,w,d,r,z0,z1):
 h=w/2;k=1/math.sqrt(2);wp=(cq.Workplane('XY').moveTo(8,-h).lineTo(d-r,-h)
 .threePointArc((d-r+r*k,-h+r-r*k),(d,-h+r)).lineTo(d,h-r)
 .threePointArc((d-r+r*k,h-r+r*k),(d-r,h)).lineTo(8,h).close())
 return wp.extrude(z1-z0).val().rotate((0,0,0),(0,0,1),a).translate((0,0,z0))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 M={'flange_r':('outer_flange_radius',29),'flange_h':('flange_height',9),'body_r':('outer_body_radius',24),'height':('height',41),'chamfer':('top_chamfer',1.2),'bore':('bore_radius',12.5),'counterbore':('bottom_counterbore_radius',19),'cb_depth':('counterbore_depth',6)}
 if mutation in M:k,v=M[mutation];n[k]=v
 rf,fh,rb,H,ch,b,cb,dep=[n[k] for k in ('outer_flange_radius','flange_height','outer_body_radius','height','top_chamfer','bore_radius','bottom_counterbore_radius','counterbore_depth')]
 s=cyl(rf,0,fh).fuse(cyl(rb,fh,H-ch)).fuse(cq.Solid.makeCone(rb,rb-ch,ch,cq.Vector(0,0,H-ch)))
 s=s.cut(cyl(b,-1,H+1)).cut(cyl(cb,-1,dep))
 for i,v in enumerate(n['slots']):
  for key,delta in [('width',.5),('flat_radial_distance',.5),('corner_R',.1)]:
   if mutation==f'group{i+1}_{key}':v[key]+=delta
  for j,a in enumerate(v['angles']):
   if mutation==f'group{i+1}_angle{j+1}':v['angles'][j]+=4
  if mutation==f'missing_group{i+1}':continue
  if mutation=='missing_A_second' and i==0:v['angles']=v['angles'][:1]
  if mutation=='swap_B_C' and i==1:v['angles']=[250]
  if mutation=='swap_B_C' and i==2:v['angles']=[105]
  for a in v['angles']:s=s.cut(slot(a,v['width'],v['flat_radial_distance'],v['corner_R'],dep,H+1))
 s=s.clean();assert len(s.Solids())==1 and s.isValid(),mutation;cq.exporters.export(s,str(path));return s
def views(s):
 p=s.rotate((0,0,0),(0,0,1),-105);q=s.rotate((0,0,0),(0,0,1),-250)
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,20,1,(1,0,0)),cut_projection(p,1,0,-1,(1,0,0)),cut_projection(q,1,0,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0143.step')
