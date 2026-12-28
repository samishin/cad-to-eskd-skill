from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,a,b,angle=360):return cq.Solid.makeCylinder(r,b-a,V(0,0,a),V(0,0,1),angle)
def cone(r,t,a,b):return cq.Solid.makeCone(r,t,b-a,V(0,0,a),V(0,0,1))
def make_model(path,mut=None):
    ro,rf,h,fl,xf,rb,zb,rg,zg,w,ang,phase,co,ci=30,38,42,8,35,21,10,24,20,5,90,-45,1,1
    if mut=='outer_dia':ro+=.4
    if mut=='flange_dia':rf+=.4
    if mut=='height':h+=.5
    if mut=='flange_h':fl+=.5
    if mut=='flat':xf+=.5
    if mut=='bore_dia':rb+=.4
    if mut=='bore_depth':zb+=.5
    if mut=='groove_radius':rg+=.5
    if mut=='groove_position':zg+=.5
    if mut=='groove_width':w+=.5
    if mut=='groove_angle':ang=80
    if mut=='groove_phase':phase=-40
    if mut=='full_groove':ang=360
    if mut=='outer_chamfer':co+=.5
    if mut=='inner_chamfer':ci+=.5
    s=cyl(rf,0,fl).fuse(cyl(ro,fl,h-co)).fuse(cone(ro,ro-co,h-co,h)).clean()
    s=s.cut(cq.Solid.makeBox(20,100,fl+2,V(xf,-50,-1)))
    s=s.cut(cyl(rb,zb,h-ci).fuse(cone(rb,rb+ci,h-ci,h)))
    g=cyl(rg,zg,zg+w,ang).rotate(V(0,0,0),V(0,0,1),phase)
    s=s.cut(g).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,22.5,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0219.step')
