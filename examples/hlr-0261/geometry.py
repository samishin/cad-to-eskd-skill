from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build(mut=None):
    h=24 if mut!='height' else 25;root0=30 if mut!='root_lower' else 31;root1=21 if mut!='root_upper' else 22;tip0=38 if mut!='crest_lower' else 39;tip1=26.6 if mut!='crest_upper' else 27.6
    s=cq.Solid.makeCone(root0,root1,h,V(0,0,0))
    hub_r=26 if mut!='hub_dia' else 27;hub_h=8 if mut!='hub_h' else 9
    s=s.fuse(cq.Solid.makeCylinder(hub_r,hub_h,V(0,0,-hub_h)))
    poly=[(root0-.5,0),(tip0,0),(tip1,h),(root1-.5,h)]
    for i in range(12):
        if mut=='tooth_missing' and i==0:continue
        angle=10 if mut!='width' else 11
        if mut=='single_width' and i==0:angle=12
        if mut=='single_width' and i==1:angle=8
        phase=(30*i-angle/2)+(5 if mut=='phase' else 0)+(3 if mut=='one_tooth_shift' and i==2 else 0)
        tooth=cq.Workplane('XZ').polyline(poly).close().revolve(angle,(0,0),(0,1)).val().rotate((0,0,0),(0,0,1),phase)
        s=s.fuse(tooth)
    s=s.cut(cq.Solid.makeCylinder(15 if mut!='bore_dia' else 16,hub_h+h+2,V(0 if mut!='bore_shift' else 1,0,-hub_h-1))).clean()
    assert s.isValid() and len(s.Solids())==1
    return s
def make_model(path,mut=None):s=build(mut);cq.exporters.export(s,str(path),exportType='STEP');return s
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0261.step')
