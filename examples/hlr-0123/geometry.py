"""Civilian rotary fixture plate, two true circular swept slots with independent opening/span."""
from pathlib import Path
import json,copy,math
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def polar(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def arc_slot(r,w,start,span,h):
 a,b,mid=start,start+span,start+span/2;ro=r+w/2;ri=r-w/2;z=-1
 tool=cq.Workplane('XY',origin=(0,0,z)).moveTo(*polar(ro,a)).threePointArc(polar(ro,mid),polar(ro,b)).lineTo(*polar(ri,b)).threePointArc(polar(ri,mid),polar(ri,a)).close().extrude(h+2).val()
 for a0 in (a,b):x,y=polar(r,a0);tool=tool.fuse(cq.Solid.makeCylinder(w/2,h+2,cq.Vector(x,y,z)))
 return tool.clean()
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'outer_radius':('outer_radius',56),'thickness':('thickness',13),'flat_x':('flat_x',49),'center_dia':('center_dia',21),'center_chamfer':('center_chamfer',1.2),'slot1_radius':('slot1_radius',29),'slot1_width':('slot1_width',7),'slot1_start':('slot1_start',25),'slot1_span':('slot1_span',85),'slot2_radius':('slot2_radius',41),'slot2_width':('slot2_width',9),'slot2_start':('slot2_start',200),'slot2_span':('slot2_span',65),'hole1_x':('hole1_x',-31),'hole1_y':('hole1_y',21),'hole1_dia':('hole1_dia',8),'hole1_counter_dia':('hole1_counter_dia',13),'hole1_counter_depth':('hole1_counter_depth',5),'hole2_x':('hole2_x',25),'hole2_y':('hole2_y',-29),'hole2_dia':('hole2_dia',10),'hole2_counter_dia':('hole2_counter_dia',15),'hole2_counter_depth':('hole2_counter_depth',6)}
 if mutation in m:k,v=m[mutation];r[k]=v
 B,H,fx,d,ch=(r[k] for k in ('outer_radius','thickness','flat_x','center_dia','center_chamfer'));d/=2
 C=lambda rad,h,x=0,y=0,z=0:cq.Solid.makeCylinder(rad,h,cq.Vector(x,y,z))
 s=C(B,H).cut(cq.Solid.makeBox(B+2,2*B+2,H+2,cq.Vector(fx,-B-1,-1))).cut(C(d,H+2,z=-1)).cut(cq.Solid.makeCone(d+ch,d,ch,cq.Vector(0,0,0))).cut(cq.Solid.makeCone(d+ch,d,ch,cq.Vector(0,0,H),cq.Vector(0,0,-1)))
 for j in (1,2):a,w,st,sp=(r[f'slot{j}_{k}'] for k in ('radius','width','start','span'));s=s.cut(arc_slot(a,w,st,sp,H))
 for j in (1,2):x,y,d,dc,depth=(r[f'hole{j}_{k}'] for k in ('x','y','dia','counter_dia','counter_depth'));s=s.cut(C(d/2,H+2,x,y,-1)).cut(C(dc/2,depth+1,x,y,H-depth))
 s=s.clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):
 c=s.rotate((0,0,0),(0,0,1),-60)
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,20,-1,(1,0,0)),cut_projection(s,1,-28,-1,(1,0,0)),cut_projection(c,1,0,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0123.step')
