from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
def hole(x,y,r,z0,z1):return cq.Solid.makeCylinder(r,z1-z0,cq.Vector(x,y,z0))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 M={'length':('length',113),'width':('width',73),'step_x':('step_x',63),'left_height':('left_height',27),'right_height':('right_height',36),'pocket1_x':('pocket1',[11,53,18,54,14]),'pocket1_y':('pocket1',[10,52,19,55,14]),'pocket1_depth':('pocket1',[10,52,18,54,15]),'inner1_x':('pocket1_inner',[17,47,23,48,19]),'inner1_y':('pocket1_inner',[16,46,24,49,19]),'inner1_depth':('pocket1_inner',[16,46,23,48,20]),'pocket2_x':('pocket2',[67,103,20,55,21]),'pocket2_y':('pocket2',[66,102,21,56,21]),'pocket2_depth':('pocket2',[66,102,20,55,22]),'inner2_x':('pocket2_inner',[75,95,26,46,26]),'inner2_y':('pocket2_inner',[74,94,27,47,26]),'inner2_depth':('pocket2_inner',[74,94,26,46,27]),'link_y':('link',[50,68,34,40,8]),'link_width':('link',[50,68,33,40,8]),'link_depth':('link',[50,68,33,39,9]),'rib_angle':('rib',[39,49,34,6,26,26,35]),'rib_width':('rib',[39,49,34,7,25,26,35]),'rib_length':('rib',[39,49,35,6,25,26,35]),'rib_center':('rib',[40,49,34,6,25,26,35])}
 if mutation in M:k,v=M[mutation];n[k]=v
 s=box(0,n['step_x'],0,n['width'],0,n['left_height']).fuse(box(n['step_x'],n['length'],0,n['width'],0,n['right_height']))
 for idx,x in enumerate(n['bosses']):
  if mutation==f'boss{idx+1}_x':x[0]+=1
  if mutation==f'boss{idx+1}_y':x[1]-=1
  if mutation==f'boss{idx+1}_r':x[2]+=0.5
  if mutation==f'boss{idx+1}_h':x[4]+=1
  if mutation==f'boss{idx+1}_hole':x[5]+=.5
  if mutation==f'boss{idx+1}_cb':x[6]+=.5
  if mutation==f'boss{idx+1}_cb_depth':x[7]+=1
  cx,cy,r,z0,z1,hr,cr,depth=x;z0=n['left_height'] if idx==0 else n['right_height']
  s=s.fuse(hole(cx,cy,r,z0,z1));s=s.cut(hole(cx,cy,hr,-1,z1+1));s=s.cut(hole(cx,cy,cr,z1-depth,z1+1))
 cx,cy,ln,w,a,z0,z1=n['rib'];z0=n['left_height']
 rib=cq.Workplane('XY').rect(ln,w).extrude(z1-z0).val().rotate((0,0,0),(0,0,1),a).translate((cx,cy,z0));s=s.fuse(rib)
 for k in ('pocket1','pocket1_inner','pocket2','pocket2_inner','link'):
  if mutation=='missing_link' and k=='link':continue
  x0,x1,y0,y1,z=n[k];s=s.cut(box(x0,x1,y0,y1,-1,z))
 s=s.clean();assert len(s.Solids())==1 and s.isValid(),mutation;cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,0,-1),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,36,-1,(1,0,0)),cut_projection(s,0,39,1,(0,1,0)),cut_projection(s,1,8,-1,(1,0,0)),cut_projection(s,1,64,1,(-1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0136.step')
