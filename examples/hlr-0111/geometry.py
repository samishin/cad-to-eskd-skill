"""Civilian asymmetrical mounting flange, two perpendicular offset ears, true root fillets."""
from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'disc_radius':('disc_radius',29),'thickness':('thickness',13),'ear1_x':('ear1_x',47),'ear1_radius':('ear1_radius',10),'ear1_root':('ear1_root_radius',4),'ear2_x':('ear2_x',-11),'ear2_y':('ear2_y',44),'ear2_radius':('ear2_radius',9),'ear2_root':('ear2_root_radius',3),'center_bore':('center_bore_dia',25),'center_chamfer':('center_chamfer',1.2),'ear1_bore':('ear1_bore_dia',8),'ear1_counterbore':('ear1_counterbore_dia',13),'ear1_counterbore_depth':('ear1_counterbore_depth',5),'ear2_bore':('ear2_bore_dia',10),'ear2_chamfer':('ear2_chamfer',0.7)}
 if mutation in m:k,v=m[mutation];r[k]=v
 B,H,x,r1,f1,u,y,r2,f2=(r[k] for k in ('disc_radius','thickness','ear1_x','ear1_radius','ear1_root_radius','ear2_x','ear2_y','ear2_radius','ear2_root_radius'))
 C=lambda rad,h,x=0,y=0,z=0:cq.Solid.makeCylinder(rad,h,cq.Vector(x,y,z))
 base=C(B,H);arm1=cq.Solid.makeBox(x,2*r1,H,cq.Vector(0,-r1,0)).fuse(C(r1,H,x,0));arm2=cq.Solid.makeBox(2*r2,y,H,cq.Vector(u-r2,0,0)).fuse(C(r2,H,u,y));s=base.fuse(arm1,arm2).clean()
 # Identify actual vertical root intersections; true fillets, not sketch-only rounding.
 for targets,rad in [([(math.sqrt(B*B-r1*r1),-r1),(math.sqrt(B*B-r1*r1),r1)],f1), ([(u-r2,math.sqrt(B*B-(u-r2)**2)),(u+r2,math.sqrt(B*B-(u+r2)**2))],f2)]:
  edge=[]
  for e in s.Edges():
   b=e.BoundingBox()
   if b.zlen>H-.001 and b.xlen<.0001 and b.ylen<.0001 and any(math.hypot(b.xmin-p[0],b.ymin-p[1])<.001 for p in targets):edge.append(e)
  assert len(edge)==2,('root edges',targets,len(edge));s=s.fillet(rad,edge).clean()
 # Centre mounting fit and actual top/bottom chamfers.
 d=r['center_bore_dia']/2;ch=r['center_chamfer'];s=s.cut(C(d,H+2,z=-1)).cut(cq.Solid.makeCone(d+ch,d,ch,cq.Vector(0,0,0))).cut(cq.Solid.makeCone(d+ch,d,ch,cq.Vector(0,0,H),cq.Vector(0,0,-1)))
 bx=x+(1 if mutation=='ear1_bore_shift' else 0);by=0;d=r['ear1_bore_dia']/2;dc=r['ear1_counterbore_dia']/2;depth=r['ear1_counterbore_depth'];s=s.cut(C(d,H+2,bx,by,-1)).cut(C(dc,depth+1,bx,by,H-depth))
 bx=u;by=y+(1 if mutation=='ear2_bore_shift' else 0);d=r['ear2_bore_dia']/2;ch=r['ear2_chamfer'];s=s.cut(C(d,H+2,bx,by,-1)).cut(cq.Solid.makeCone(d+ch,d,ch,cq.Vector(bx,by,H),cq.Vector(0,0,-1))).clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,-10,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0111.step')
