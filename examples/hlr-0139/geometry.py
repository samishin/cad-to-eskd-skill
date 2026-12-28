from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def ellipse(cx,cy,a,b,z0,z1):
 return cq.Workplane('XY').center(cx,cy).ellipse(a,b).extrude(z1-z0).val().translate((0,0,z0))
def window(x0,x1,y0,y1,r0,r1,r2,r3,z0,z1):
 k=1/math.sqrt(2);w=cq.Workplane('XY').moveTo(x0+r0,y0).lineTo(x1-r1,y0).threePointArc((x1-r1+r1*k,y0+r1-r1*k),(x1,y0+r1)).lineTo(x1,y1-r2).threePointArc((x1-r2+r2*k,y1-r2+r2*k),(x1-r2,y1)).lineTo(x0+r3,y1).threePointArc((x0+r3-r3*k,y1-r3+r3*k),(x0,y1-r3)).lineTo(x0,y0+r0).threePointArc((x0+r0-r0*k,y0+r0-r0*k),(x0+r0,y0)).close()
 return w.extrude(z1-z0).val().translate((0,0,z0))
def cyl(x,y,r,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,cq.Vector(x,y,z0))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 M={'outer_a':('outer',2,51),'outer_b':('outer',3,34),'outer_cx':('outer',0,.5),'outer_cy':('outer',1,.5),'outer_h':('outer',5,13),'boss_a':('boss',2,38),'boss_b':('boss',3,24),'boss_cx':('boss',0,3),'boss_cy':('boss',1,0),'boss_h':('boss',5,21)}
 if mutation in M:k,i,v=M[mutation];n[k][i]=v
 if mutation=='outer_rotated':
  so=ellipse(*n['outer']).rotate((0,0,0),(0,0,1),2)
 else:so=ellipse(*n['outer'])
 n['boss'][4]=n['outer'][5];so=so.fuse(ellipse(*n['boss']))
 for i,v in enumerate(n['windows']):
  for key,j,delta in [('x0',0,1),('x1',1,1),('y0',2,1),('y1',3,1),('r1',4,.5),('r2',5,.5),('r3',6,.5),('r4',7,.5),('depth',9,1)]:
   if mutation==f'win{i+1}_{key}':v[j]+=delta
  if mutation==f'win{i+1}_swapR':v[4],v[6]=v[6],v[4]
  if mutation==f'win{i+1}_shift':
   v[0]+=1;v[1]+=1
  if i==0:v[9]=n['boss'][5]
  so=so.cut(window(*v))
 for i,v in enumerate(n['holes']):
  for key,j,delta in [('x',0,.5),('y',1,.5),('r',2,.25),('cb',3,.25),('depth',4,.5)]:
   if mutation==f'h{i+1}_{key}':v[j]+=delta
  x,y,r,Rc,dep,side=v;so=so.cut(cyl(x,y,r,-1,22))
  if Rc:
   if mutation==f'h{i+1}_side':side='bottom' if side=='top' else 'top'
   z0,z1=(n['outer'][5]-dep,n['outer'][5]+1) if side=='top' else (-1,dep);so=so.cut(cyl(x,y,Rc,z0,z1))
 so=so.clean();assert len(so.Solids())==1 and so.isValid(),mutation;cq.exporters.export(so,str(path));return so
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),cut_projection(s,1,-9,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0139.step')
