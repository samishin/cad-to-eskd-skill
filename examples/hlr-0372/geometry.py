"""Civil educational solid, exact authored nominal sources only."""
from pathlib import Path
import math,json,hashlib,copy
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def model(path,m=None):
 a=cq.Solid.makeBox(120,90,8);h=[(25,80,4),(104,16,5)]
 if m=='base_shift':h[0]=(28,80,4)
 if m=='base_radius':h[1]=(104,16,4)
 for x,y,r in h:a=a.cut(cq.Solid.makeCylinder(r,10,V(x,y,-1)))
 A=[(12,8),(60,8),(60,42),(42,42)];B=[(35,8),(78,8),(78,35),(63,35)]
 y0=21 if m=='A_shift'else 20;x0=84 if m=='B_shift'else 83
 w=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y0,z)for x,z in A],close=True),[],V(0,5 if m=='A_thin'else 6,0));v=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x0,y,z)for y,z in B],close=True),[],V(8,0,0))
 w=w.cut(cq.Solid.makeCylinder(6 if m=='A_radius'else 7,3 if m=='A_blind'else 9,V(51,y0-1,24 if m=='A_hole_shift'else 26),V(0,1,0)))
 v=v.cut(cq.Solid.makeBox(10,6,6 if m=='B_closed'else 8,V(x0-1,64 if m=='B_notch_shift'else 65,28)))
 body=a.fuse(w,v).clean();assert body.isValid() and len(body.Solids())==1;cq.exporters.export(body,str(path),exportType='STEP')
def views(s):return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,23,1,(-1,0,0)),cut_projection(s,0,87,1,(0,1,0)),cut_projection(s,0,51,1,(0,1,0)),cut_projection(s,1,68,1,(-1,0,0)))
if __name__=='__main__':model(ROOT/'SPURV-0372.step')
