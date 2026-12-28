from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
OUT=[(40,0),(40,24),(50,24),(50,29),(38,29),(18,65)]
IN=[(36,0),(36,22),(34,22),(34,29),(16,60),(15,60),(15,65)]
def build(mut=None):
    ou=OUT.copy();inn=IN.copy()
    if mut=='outer_cone':ou[-1]=(19,65)
    if mut=='base_diameter':ou[0]=(41,0);ou[1]=(41,24)
    if mut=='flange_diameter':ou[2]=(51,24);ou[3]=(51,29)
    if mut=='flange_z':ou[1]=(40,23);ou[2]=(50,23)
    if mut=='flange_height':ou[3]=(50,30);ou[4]=(38,30)
    if mut=='height':ou[-1]=(18,66);inn[-1]=(15,66)
    if mut=='lower_bore':inn[0]=(35,0);inn[1]=(35,22)
    if mut=='lower_land':inn[1]=(36,21);inn[2]=(34,21)
    if mut=='middle_bore':inn[2]=(33,22);inn[3]=(33,29)
    if mut=='inner_cone':inn[4]=(17,60)
    if mut=='upper_bore':inn[-1]=(14,65);inn[-2]=(14,60)
    if mut=='upper_land':inn[4]=(16,59);inn[5]=(15,59)
    ps=ou+inn[::-1]
    s=cq.Workplane('XZ').polyline(ps).close().revolve(360,(0,0),(0,1)).val()
    for i,ang in enumerate((0,90,180,270)):
        if mut=='missing_hole' and i==0:continue
        if mut=='hole_phase':ang+=15
        rr=44 if mut!='hole_pcd' else 43;d=3 if mut!='hole_diameter' else 3.5
        a=math.radians(ang);s=s.cut(cq.Solid.makeCylinder(d,8,V(rr*math.cos(a),rr*math.sin(a),23)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    return s
def make_model(path,mut=None):s=build(mut);cq.exporters.export(s,str(path),exportType='STEP');return s
def views(s):
    f=hlr(s,(0,-1,0),(1,0,0));t=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s.rotate((0,0,0),(0,0,1),-45),1,0,-1,(1,0,0))
    return f,t,a,b
if __name__=='__main__':make_model(ROOT/'SPURV-0257.step')
