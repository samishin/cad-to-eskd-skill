"""Civilian instrument enclosure, actual inclined blind rectangular cavity plus independent bores."""
from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'length':('length',111),'width':('width',71),'height':('top_height',33),'step_x':('step_x',81),'step_height':('step_height',27),'pocket_x':('pocket_x',36),'pocket_y':('pocket_y',36),'pocket_width_y':('pocket_width_y',17),'pocket_width_normal':('pocket_width_normal',21),'pocket_angle':('pocket_angle_from_vertical',35),'pocket_depth':('pocket_depth_axis',21),'bore1_x':('bore1_x',16),'bore1_y':('bore1_y',16),'bore1_dia':('bore1_dia',9),'bore1_depth':('bore1_depth',11),'bore1_chamfer':('bore1_chamfer',1),'bore2_x':('bore2_x',66),'bore2_y':('bore2_y',16),'bore2_dia':('bore2_dia',11),'bore2_chamfer':('bore2_chamfer',0.7),'bore3_x':('bore3_x',91),'bore3_z':('bore3_z',14),'bore3_dia':('bore3_dia',7),'bore3_depth':('bore3_depth',19),'bore3_chamfer':('bore3_chamfer',0.7)}
 if mutation in m:k,v=m[mutation];r[k]=v
 L,W,H,a,h=(r[k] for k in ('length','width','top_height','step_x','step_height'));s=cq.Solid.makeBox(L,W,H).cut(cq.Solid.makeBox(L-a,W,H-h,cq.Vector(a,0,h)))
 theta=math.radians(r['pocket_angle_from_vertical']);n=cq.Vector(math.sin(theta),0,-math.cos(theta));p=cq.Vector(r['pocket_x'],r['pocket_y'],H);q=p-n*15
 wp=cq.Workplane(cq.Plane(origin=q,xDir=cq.Vector(0,1,0),normal=n));tool=wp.rect(r['pocket_width_y'],r['pocket_width_normal']).extrude(r['pocket_depth_axis']+15).val();s=s.cut(tool)
 # Top bores: blind floor and independent through hole. Entry chamfers conical, no assumed drill point.
 for j in (1,2):
  x,y,rad,c=(r[f'bore{j}_{k}'] for k in ('x','y','dia','chamfer'));rad/=2;n=cq.Vector(0,0,-1);start=cq.Vector(x,y,H);depth=r['bore1_depth'] if j==1 else H+1
  s=s.cut(cq.Solid.makeCylinder(rad,depth,start,n)).cut(cq.Solid.makeCone(rad+c,rad,c,start,n))
 x,z,rad,depth,c=(r[f'bore3_{k}'] for k in ('x','z','dia','depth','chamfer'));rad/=2;n=cq.Vector(0,1,0);p=cq.Vector(x,0,z);s=s.cut(cq.Solid.makeCylinder(rad,depth,p,n)).cut(cq.Solid.makeCone(rad+c,rad,c,p,n)).clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,35,-1,(1,0,0)),cut_projection(s,1,15,-1,(1,0,0)),cut_projection(s,0,90,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0109.step')
