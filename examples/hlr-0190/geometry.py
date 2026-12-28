from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':65,'flange_diameter':51,'flange_length':11,'body_diameter':45,'chamfer_left':1.5,'chamfer_right':2.5}.items():
  if mutation==k:n[k]=v
 for key,k,v in [('groove','x_start',36),('groove','width',6),('groove','diameter',39),('bore','diameter',13),('bore','angle_deg',13),('bore','entry_y',-5),('bore','entry_z',1)]:
  if mutation==key+'_'+k:n[key][k]=v
 if mutation=='bore_reverse':n['bore']['angle_deg']=-12
 if mutation=='bore_mirror':n['bore']['angle_deg']=-12;n['bore']['entry_y']=6
 if mutation=='bore_entry_flip':n['bore']['entry_y']=-6+64*math.tan(math.radians(12));n['bore']['angle_deg']=-12
 if mutation=='groove_other_side':n['groove']['x_start']=15
 if mutation=='chamfer_swap':n['chamfer_left'],n['chamfer_right']=n['chamfer_right'],n['chamfer_left']
 if mutation=='bore_wrong_plane':n['bore']['entry_y']=0;n['bore']['entry_z']=-6
 L=n['length'];a=n['flange_length'];r=n['flange_diameter']/2;rr=n['body_diameter']/2;cl=n['chamfer_left'];cr=n['chamfer_right']
 V=cq.Vector;d=V(1,0,0)
 def cyl(r,x,l):return cq.Solid.makeCylinder(r,l,V(x,0,0),d)
 s=cq.Solid.makeCone(r-cl,r,cl,V(0,0,0),d).fuse(cyl(r,cl,a-cl)).fuse(cyl(rr,a,L-a-cr)).fuse(cq.Solid.makeCone(rr,rr-cr,cr,V(L-cr,0,0),d)).clean()
 g=n['groove'];s=s.cut(cyl(rr+2,g['x_start'],g['width']).cut(cyl(g['diameter']/2,g['x_start'],g['width'])))
 h=n['bore'];th=math.radians(h['angle_deg']);v=V(math.cos(th),math.sin(th),0)
 if mutation=='bore_wrong_plane':v=V(math.cos(th),0,math.sin(th))
 p=V(0,h['entry_y'],h['entry_z'])-v*15
 if mutation=='bore_blind':ll=55
 else:ll=L/math.cos(th)+30
 s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,ll,p,v)).clean()
 assert s.isValid() and len(s.Solids())==1;cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,2,0,1,(1,0,0)),cut_projection(s,0,15,1,(0,1,0)),hlr(s,(1,0,0),(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0190.step')
