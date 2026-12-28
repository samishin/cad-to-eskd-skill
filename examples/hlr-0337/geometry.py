"""Civil two actual geometric relief bands: no normative knurling/process claim."""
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
    body=R['body'];ro=body['outer_diameter_mm']/2;rw=body['smooth_waist_diameter_mm']/2;L=body['length_mm'];w0,w1=body['smooth_waist_z_mm'];a=dict(R['round_band']);b=dict(R['flat_band']);slot=dict(R['end_slot'])
    if mut=='outer_d':ro+=.4
    if mut=='length':L+=.5
    if mut=='waist_d':rw+=.25
    if mut=='waist_lost':rw=ro
    if mut=='waist_station':w0+=.5
    if mut=='round_radius':a['groove_cylinder_radius_mm']+=.2
    if mut=='round_count':a['count']-=1
    if mut=='round_phase':a['phase_deg']+=4
    if mut=='round_boundary':a['z_mm']=[8,29]
    if mut=='flat_width':b['groove_width_mm']+=.3
    if mut=='flat_floor':b['groove_floor_radius_mm']+=.3
    if mut=='flat_phase':b['phase_deg']+=5
    if mut=='flat_boundary':b['z_mm']=[41,61]
    if mut=='end_slot_width':slot['width_mm']+=.5
    if mut=='end_slot_depth':slot['z_mm']=[69,76]
    s=cq.Solid.makeCylinder(ro,L)
    if rw<ro:s=s.cut(cq.Solid.makeCylinder(ro+2,w1-w0,V(0,0,w0)).cut(cq.Solid.makeCylinder(rw,w1-w0+2,V(0,0,w0-1))))
    for i in range(a['count']):
        t=math.radians(a['phase_deg']+a['pitch_deg']*i);cx,cy=polar((0,0),a['groove_center_radius_mm'],t);z0,z1=a['z_mm'];tool=cq.Solid.makeCylinder(a['groove_cylinder_radius_mm'],z1-z0,V(cx,cy,z0));s=s.cut(tool)
    for i in range(b['count']):
        phi=b['phase_deg']+b['pitch_deg']*i;z0,z1=b['z_mm'];w=b['groove_width_mm'];x=b['groove_floor_radius_mm'];tool=cq.Solid.makeBox(ro+2-x,w,z1-z0,V(x,-w/2,z0)).rotate((0,0,0),(0,0,1),phi);s=s.cut(tool)
    z0,_=slot['z_mm'];w=slot['width_mm'];s=s.cut(cq.Solid.makeBox(2*(ro+2),w,L-z0+1,V(-ro-2,-w/2,z0))).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    # Look along open tool-slot direction +X, making true slot depth visible without a longitudinal section of a solid handle.
    return hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(0,1,0)),[cut_projection(s,2,z,1,(0,1,0)) for z in R['section_z_mm']]
if __name__=='__main__':model(ROOT/'SPURV-0337.step')
