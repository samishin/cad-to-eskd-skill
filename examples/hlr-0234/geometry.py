from pathlib import Path
import json,math,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mutation=None):
    s=cq.Solid.makeBox(100+(0.5 if mutation=='base_length' else 0),64,20,V(0,0,0))
    p1_left,p1_right=(28,38) if mutation!='wedge1_reverse' else (38,28)
    if mutation=='wedge1_height':p1_right+=0.7
    x1,x2=10,32
    if mutation=='wedge1_shift':x1+=.5;x2+=.5
    w1=cq.Wire.makePolygon([V(x,8,z) for x,z in [(x1,20),(x2,20),(x2,p1_right),(x1,p1_left)]],close=True)
    s=s.fuse(cq.Solid.extrudeLinear(w1,[],V(0,20,0)))
    p2_low,p2_high=(27,41) if mutation!='wedge2_reverse' else (41,27)
    if mutation=='wedge2_height':p2_high+=.5
    y1,y2=36,58
    if mutation=='wedge2_shift':y1+=.5;y2+=.5
    w2=cq.Wire.makePolygon([V(68,y,z) for y,z in [(y1,20),(y2,20),(y2,p2_high),(y1,p2_low)]],close=True)
    s=s.fuse(cq.Solid.extrudeLinear(w2,[],V(22,0,0)))
    s=s.fuse(cq.Solid.makeBox(18,16,4+(0.5 if mutation=='P3_height' else 0),V(8,40,20)))
    if mutation!='missing_P4':s=s.fuse(cq.Solid.makeBox(20,14,6,V(74+(0.5 if mutation=='P4_shift' else 0),10,20)))
    cy=25+(0.5 if mutation=='sphere_y' else 0);cx=50+(0.5 if mutation=='sphere_x' else 0);cz=25+(0.5 if mutation=='sphere_z' else 0);r=12+(0.4 if mutation=='sphere_r' else 0)
    if mutation=='sphere_through':cz=8
    if mutation=='replace_sphere':cavity=cq.Solid.makeCylinder(math.sqrt(119),7,V(cx,cy,13))
    else:cavity=cq.Solid.makeSphere(r,V(cx,cy,cz),angleDegrees1=-90,angleDegrees2=90)
    s=s.cut(cavity).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,25,-1,(1,0,0)),cut_projection(s,0,80,1,(0,1,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0234.step')
