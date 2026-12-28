from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
 h=14+(1 if mut=='height' else 0);r=24+(1 if mut=='outer' else 0);minor=10.9175+(.2 if mut=='minor' else 0)
 s=cq.Solid.makeCylinder(r,h)
 e1,e2=34+(1 if mut=='upper_end' else 0),40+(1 if mut=='lower_end' else 0)
 y1,y2=12+(1 if mut=='upper_width' else 0),-14-(1 if mut=='lower_width' else 0)
 w=2+(.2 if mut=='slot' else 0); shift=.8 if mut=='slot_shift' else 0
 s=s.fuse(cq.Solid.makeBox(e1-18,y1-w,h,V(18,w,0))).fuse(cq.Solid.makeBox(e2-18,-w-y2,h,V(18,y2,0)))
 s=s.cut(cq.Solid.makeCylinder(minor,h+2,V(0,0,-1)))
 s=s.cut(cq.Solid.makeBox(50,2*w,h+2,V(0,-w+shift,-1)))
 c1=(30+(.3 if mut=='upper_hole_x' else 0),7+(.3 if mut=='upper_hole_y' else 0));c2=(35,-8+(.3 if mut=='lower_hole_y' else 0))
 if mut=='swap_hole_y':c1,c2=(30,8),(35,-7)
 if mut=='mirror':s=s.mirror('XZ');c1=(c1[0],-c1[1]);c2=(c2[0],-c2[1])
 for x,y in (c1,c2):s=s.cut(cq.Solid.makeCylinder(3+(.1 if mut=='hole_d' else 0),h+2,V(x,y,-1)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),cut_projection(s,0,30,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0259.step')
