from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def sector(a,b,z0,z1,r=40):
    return cq.Solid.makeCylinder(r,z1-z0,V(0,0,z0),V(0,0,1),b-a).rotate(V(0,0,0),V(0,0,1),a)
def make_model(path,m=None):
    Rb=30.5 if m=='body_d' else 30;top=60.5 if m=='height' else 60
    Rf=36.5 if m=='flange_d' else 36;hf=8.5 if m=='flange_h' else 8
    s=cq.Solid.makeCylinder(Rf,hf).cut(box(31.5 if m=='flat' else 32,-45,-1,45,45,hf+1))
    s=s.fuse(cq.Solid.makeCylinder(Rb,top-hf,V(0,0,hf)))
    s=s.cut(cq.Solid.makeCylinder(20.5 if m=='bore_d' else 20,top+2,V(0,0,-1)))
    s=s.cut(cq.Solid.makeCylinder(23.5 if m=='counter_d' else 23,(11 if m=='counter_depth' else 10)+1,V(0,0,-1)))
    # Four exact angular sectors sharing the radial interface.
    rows=[(10,30,34,top+1),(30,65,34,42),(190,205,28,top+1),(160,190,28,36)]
    if m=='shift_p1':rows[:2]=[(11,31,34,top+1),(31,66,34,42)]
    if m=='mirror_p1':rows[1]=(-25,10,34,42);rows[0]=(10,30,34,top+1)
    if m=='closed_p1':rows[0]=(10,30,34,58)
    if m=='p1_short':rows[1]=(30,64,34,42)
    if m=='p1_depth':rows[0]=(10,30,35,top+1);rows[1]=(30,65,35,42)
    if m=='p1_height':rows[1]=(30,65,34,43)
    if m=='missing_branch':rows.pop(3)
    if m=='p2_width':rows[2]=(190,206,28,top+1)
    if m=='p2_shift':rows[2]=(192,207,28,top+1);rows[3]=(162,192,28,36)
    if m=='p2_height':rows[3]=(160,190,28,37)
    if m=='p2_depth':rows[2]=(190,205,27,top+1);rows[3]=(160,190,27,36)
    if m=='p2_disconnected':rows[3]=(160,189,28,36)
    for a,b,z0,z1 in rows:
        s=s.cut(sector(a,b,z0,z1))
    if m=='extra_slot':s=s.cut(sector(95,99,44,52))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return (hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(0,0,1),(0,1,0)),
      cut_projection(s,1,0,-1,(1,0,0)),*[cut_projection(s,2,z,1,(0,1,0)) for z in (32,39,50)])
if __name__=='__main__':make_model(ROOT/'SPURV-0269.step')
