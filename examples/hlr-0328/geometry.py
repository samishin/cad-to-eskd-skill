"""Civil educational three open level pockets with two curved walls and a single lateral connection."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def bx(radius,side,y):return side*(104-math.sqrt(radius*radius-y*y))
def pocket(i,z,mut=None):
    a=30;r1=78;r2=84
    if mut=='left_arc_radius':r1=77
    if mut=='middle_arc_radius':r2=85
    if mut=='wall_plane' and i==0:
        return box(-62,-a,z,-26,a,45)
    w=cq.Workplane('XY',origin=(0,0,z))
    if i==0:
        w=w.moveTo(-62,-a).lineTo(bx(r1,-1,-a),-a).threePointArc((bx(r1,-1,0),0),(bx(r1,-1,a),a)).lineTo(-62,a).close()
    elif i==1:
        w=w.moveTo(bx(r2,-1,-a),-a).lineTo(bx(84,1,-a),-a).threePointArc((bx(84,1,0),0),(bx(84,1,a),a)).lineTo(bx(r2,-1,a),a).threePointArc((bx(r2,-1,0),0),(bx(r2,-1,-a),-a)).close()
    else:
        rr=79 if mut=='right_arc_radius' else 78
        w=w.moveTo(bx(rr,1,-a),-a).lineTo(62,-a).lineTo(62,a).lineTo(bx(rr,1,a),a).threePointArc((bx(rr,1,0),0),(bx(rr,1,-a),-a)).close()
    return w.extrude(45-z).val()
def model(path,mut=None):
    s=box(-70,-40,0,71 if mut=='outer_x' else 70,40,44)
    zs=[8,16,24]
    if mut=='floor1':zs[0]=9
    if mut=='floor2':zs[1]=17
    if mut=='floor3':zs[2]=25
    if mut=='swap_floor':zs[0],zs[1]=zs[1],zs[0]
    if mut=='floor_through':zs[0]=-1
    for i,z in enumerate(zs):s=s.cut(pocket(i,z,mut))
    if mut!='no_window':
        y0,y1=(-5,5) if mut!='window_shift_y' else (-2,8)
        z0,z1=(20,30) if mut!='window_shift_z' else (21,31)
        if mut=='window_short':x1=-23
        else:x1=-12
        if mut=='window_width':y0=-6;y1=6
        if mut=='window_height':z1=32
        if mut=='window_to_top':z1=45
        s=s.cut(box(-34,y0,z0,x1,y1,z1))
    if mut=='connect3':s=s.cut(box(12,-5,26,34,5,35))
    if mut=='second_window':s=s.cut(box(-34,12,22,-12,18,32))
    if mut=='outer_window':s=s.cut(box(-72,-4,20,-55,4,30))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
    s=cq.importers.importStep(str(path)).vals();assert len(s)==1 and len(s[0].Solids())==1 and s[0].isValid()
    return s[0].Solids()[0]
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,16,1,(-1,0,0)),cut_projection(s,0,-23,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0328.step')
