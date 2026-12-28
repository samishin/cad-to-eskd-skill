from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
POL1=[(-25,-10),(-20,-15),(20,-15),(25,-10),(25,15),(-25,15)]
POL2=[(-20,-8),(-16,-12),(16,-12),(20,-8),(20,8),(16,12),(-16,12),(-20,8)]
def prism(poly):return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,0) for x,y in poly+[poly[0]]]),[],V(0,0,40))
def local_void(poly,lo,hi,split,base,angle,step,step_positive,roof=False,mut=None):
    p=prism(poly);m=math.tan(math.radians(angle));parts=[]
    for a,b,off in [(lo,split,0 if step_positive else step),(split,hi,step if step_positive else 0)]:
        def z(u):return base+(u-lo)*m+off
        pts=[V(a,-30,z(a)),V(b,-30,z(b)),V(b,-30,40),V(a,-30,40)];w=cq.Wire.makePolygon(pts+[pts[0]]);p2=cq.Solid.extrudeLinear(w,[],V(0,60,0));parts.append(p.intersect(p2))
    q=parts[0].fuse(parts[1]);
    if roof:q=q.cut(cq.Solid.makeBox(60,20,20,V(-30,10+(mut=='roof_shift'),28+(mut=='roof_height'))))
    return q.clean()
def make_model(path,mut=None):
    s=cq.Solid.makeBox(150+(mut=='plate_length'),100,36)
    a=local_void(POL1,-25,25,7+(mut=='step_shift_A'),10,0 if mut=='flat_A' else 15,4+(mut=='step_height_A'),True,mut!='no_roof',mut)
    b=local_void(POL2,-20,20,-6+(mut=='step_shift_B'),12,0 if mut=='flat_B' else 10,5+(mut=='step_height_B'),False)
    ca=(38+(mut=='shift_A'),32);cb=(108,68+(mut=='shift_B'));ang=-30+(mut=='angle_B')
    if mut=='swap_slopes':a=local_void(POL1,-25,25,7,10,10,4,True,True);b=local_void(POL2,-20,20,-6,12,15,5,False)
    s=s.cut(a.translate(V(*ca,0))).cut(b.rotate(V(0,0,0),V(0,0,1),ang).translate(V(*cb,0))).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):
    sb=s.translate(V(-108,-68,0)).rotate(V(0,0,0),V(0,0,1),30)
    return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,32,-1,(1,0,0)),cut_projection(sb,1,0,-1,(1,0,0)),cut_projection(s,0,38,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0295.step')
