from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':71,'head_length':9,'square_length':15,'square_af':17,'pin_diameter':19,'chamfer':1.2}.items():
  if mutation==k:n[k]=v
 if mutation=='ecc_y':n['pin_center'][0]=4
 if mutation=='ecc_z':n['pin_center'][1]=-3
 if mutation=='ecc_flip':n['pin_center'][0]=-3
 if mutation=='head_width':
  for p in n['head_vertices']:
   if p[0]==14:p[0]=15
 if mutation=='head_height':
  for p in n['head_vertices']:
   if p[1]==16:p[1]=17
 if mutation=='head_clip':n['head_vertices'][2][1]=9
 if mutation=='head_clip_other':n['head_vertices']=[[-14,-10],[14,-10],[14,16],[-8,16],[-14,10]]
 for key,k,v in [('notch','x_start',39),('notch','width',7),('notch','depth',5),('hole','x',59),('hole','diameter',6)]:
  if mutation==key+'_'+k:n[key][k]=v
 L=n['length'];a=n['head_length'];b=a+n['square_length'];af=n['square_af'];y,z=n['pin_center'];r=n['pin_diameter']/2;ch=n['chamfer']
 s=cq.Workplane('YZ').polyline(n['head_vertices']).close().extrude(a).val()
 s=s.fuse(cq.Solid.makeBox(n['square_length'],af,af,cq.Vector(a,-af/2,-af/2)))
 s=s.fuse(cq.Solid.makeCylinder(r,L-b-ch,cq.Vector(b,y,z),cq.Vector(1,0,0))).fuse(cq.Solid.makeCone(r,r-ch,ch,cq.Vector(L-ch,y,z),cq.Vector(1,0,0))).clean()
 q=n['notch'];s=s.cut(cq.Solid.makeBox(q['width'],40,q['depth']+2,cq.Vector(q['x_start'],y-20,z+r-q['depth'])))
 q=n['hole'];direction=cq.Vector(0,0,1);p=cq.Vector(q['x'],y,z-r-1)
 if mutation=='hole_y_offset':p.y+=1
 if mutation=='hole_other_axis':direction=cq.Vector(0,1,0);p=cq.Vector(q['x'],y-r-1,z)
 s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,2*r+2,p,direction)).clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,3,-1,(1,0,0)),cut_projection(s,0,14,1,(0,1,0)),cut_projection(s,0,4,1,(0,1,0)),hlr(s,(1,0,0),(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0178.step')
