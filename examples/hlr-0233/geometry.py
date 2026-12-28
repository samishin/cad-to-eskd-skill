from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cyl(r,a,b,angle=360):return cq.Solid.makeCylinder(r,b-a,V(0,0,a),V(0,0,1),angle)
def make_model(path,mut=None):
    rf,ro,rr,h,fl,xf,rb,zb,rim,c=32,26,28,48,8,30,20,8,42,1
    if mut=='outer_dia':ro+=.4
    if mut=='flange_dia':rf+=.4
    if mut=='height':h+=.5
    if mut=='flange_h':fl+=.5
    if mut=='flat':xf+=.5
    if mut=='bore_dia':rb+=.4
    if mut=='bore_depth':zb+=.5
    if mut=='rim_dia':rr+=.5
    if mut=='rim_level':rim+=.5
    if mut=='chamfer':c+=.5
    s=cyl(rf,0,fl).fuse(cyl(ro,fl,rim)).fuse(cyl(rr,rim,h-c)).fuse(cq.Solid.makeCone(rr,rr-c,c,V(0,0,h-c),V(0,0,1))).clean()
    s=s.cut(cq.Solid.makeBox(20,100,fl+2,V(xf,-50,-1)))
    s=s.cut(cyl(rb,zb,h+1))
    for j,(z,ht,a,span) in enumerate(((14,9,-60,50),(28,8,65,40))):
        if mut==f'win{j}_z':z+=.5
        if mut==f'win{j}_h':ht+=.5
        if mut==f'win{j}_phase':a+=2
        if mut==f'win{j}_span':span+=2
        s=s.cut(cyl(ro+5,z,z+ht,span).rotate(V(0,0,0),V(0,0,1),a))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),*[cut_projection(s.rotate(V(0,0,0),V(0,0,1),-angle),1,0,-1,(1,0,0)) for angle in (-35,85)],cut_projection(s,2,18,1,(1,0,0)),cut_projection(s,2,32,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0233.step')
