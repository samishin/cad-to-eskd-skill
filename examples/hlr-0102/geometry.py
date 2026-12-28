"""Civilian instrument flange with two non-coaxial opening addresses and a single eccentric stepped bore."""
from pathlib import Path
import json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 r=copy.deepcopy(R['nominal']);m={'base_radius':('base_radius',49),'base_height':('base_height',17),'ring_outer':('ring_outer_radius',41),'ring_inner':('ring_inner_radius',31),'ring_height':('ring_height',6),'flat':('flat_x',43),'boss_x':('boss_x',-14),'boss_y':('boss_y',1),'boss_radius':('boss_radius',14),'boss_height':('boss_height',15),'bore1_radius':('bore1_radius',6.5),'counterbore_radius':('counterbore_radius',9.5),'counterbore_floor':('counterbore_floor',23),'bore2_x':('bore2_x',21),'bore2_y':('bore2_y',9),'bore2_radius':('bore2_radius',5.5)}
 if mutation in m:k,v=m[mutation];r[k]=v
 B,H,ro,ri,rh,fx,bx,by,br,bh,d1,d2,floor,x2,y2,r2=(r[k] for k in ('base_radius','base_height','ring_outer_radius','ring_inner_radius','ring_height','flat_x','boss_x','boss_y','boss_radius','boss_height','bore1_radius','counterbore_radius','counterbore_floor','bore2_x','bore2_y','bore2_radius'))
 C=lambda rad,h,x=0,y=0,z=0:cq.Solid.makeCylinder(rad,h,cq.Vector(x,y,z))
 base=C(B,H).cut(cq.Solid.makeBox(B+2,2*B+2,H+2,cq.Vector(fx,-B-1,-1)));ring=C(ro,rh,z=H).cut(C(ri,rh+2,z=H-1));boss=C(br,bh,bx,by,H)
 s=base.fuse(ring,boss).cut(C(d1,H+bh+2,bx,by,-1)).cut(C(d2,H+bh-floor+1,bx,by,floor)).cut(C(r2,H+2,x2,y2,-1)).clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s

def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,8,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0102.step')
