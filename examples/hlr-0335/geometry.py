"""Civil three open rounded axial slots, no clamping or strength claim."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def polar(c,r,t):return (c[0]+r*math.cos(t),c[1]+r*math.sin(t))
def model(path,mut=None):
    body=R['body'];ro=body['outer_diameter_mm']/2;ri=body['bore_diameter_mm']/2;L=body['length_mm'];slots=[dict(a) for a in R['slots']]
    if mut=='outer_d':ro+=.4
    if mut=='bore_d':ri+=.4
    if mut=='length':L+=.5
    if mut=='swap_open_ends':slots[0]['open_end'],slots[1]['open_end']=slots[1]['open_end'],slots[0]['open_end']
    if mut=='wrong_cap_station':slots[0]['cap_center_z_mm']+=.4
    if mut=='wrong_equal_station_swap':slots[0]['cap_center_z_mm'],slots[1]['cap_center_z_mm']=slots[1]['cap_center_z_mm'],slots[0]['cap_center_z_mm']
    if mut=='wrong_width':slots[2]['width_mm']+=.4;slots[2]['cap_radius_mm']=slots[2]['width_mm']/2
    if mut=='wrong_azimuth':slots[1]['azimuth_deg']+=3
    if mut=='wrong_cap_radius':slots[1]['cap_radius_mm']-=.25
    s=cq.Solid.makeCylinder(ro,L).cut(cq.Solid.makeCylinder(ri,L+2,V(0,0,-1)))
    for i,a in enumerate(slots):
        if mut=='missing_slot' and i==1:continue
        w=a['width_mm'];r=a['cap_radius_mm'];z=a['cap_center_z_mm'];upper=a['open_end']=='upper';phi=a['azimuth_deg'];start=0.0
        if mut=='not_through_wall' and i==1:start=ri+1
        lo,hi=(z,L+1) if upper else (-1,z)
        straight=cq.Solid.makeBox(ro+2-start,w,hi-lo,V(start,-w/2,lo));cap=cq.Solid.makeCylinder(r,ro+2-start,V(start,0,z),V(1,0,0))
        t=straight if mut=='square_cap' and i==1 else straight.fuse(cap).clean()
        s=s.cut(t.rotate((0,0,0),(0,0,1),phi)).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    side=[]
    for a in R['slots']:
        t=math.radians(a['azimuth_deg']);side.append(hlr(s,(math.cos(t),math.sin(t),0),(-math.sin(t),math.cos(t),0)))
    top=hlr(s,(0,0,1),(1,0,0));sections=[cut_projection(s,2,z,1,(1,0,0)) for z in R['stations_mm']]
    return side,top,sections
if __name__=='__main__':model(ROOT/'SPURV-0335.step')
