from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    l,w,lo,hi,x0,angle,c=92,46,18,38,25,45,1
    bx,by,br=16,32,6;ex,ey,er=92,13,9;px0,px1,px2,py0,py1,z1,z2=54,66,78,27,39,30,34
    if mut=='length':l+=.5
    if mut=='width':w+=.5
    if mut=='low_height':lo+=.5
    if mut=='high_height':hi+=.5
    if mut=='slope_x':x0+=.5
    if mut=='slope_angle':angle=44
    if mut=='chamfer':c+=.5
    if mut=='bore_x':bx+=.5
    if mut=='bore_y':by+=.5
    if mut=='bore_dia':br+=.5
    if mut=='cutout_y':ey+=.5
    if mut=='cutout_r':er+=.5
    if mut=='pocket_x':px1+=.5
    if mut=='pocket_width':py1+=.5
    if mut=='pocket_depth1':z1+=.5
    if mut=='pocket_depth2':z2+=.5
    x1=x0+(hi-lo)/math.tan(math.radians(angle))
    outline=[(0,0),(l,0),(l,hi),(x1,hi),(x0,lo),(c,lo),(0,lo-c)]
    s=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,0,z) for x,z in outline],close=True),[],V(0,w,0))
    s=s.cut(cq.Solid.makeCylinder(br,hi+2,V(bx,by,-1),V(0,0,1)))
    s=s.cut(cq.Solid.makeCylinder(er,hi+2,V(ex,ey,-1),V(0,0,1)))
    s=s.cut(cq.Solid.makeBox(px1-px0,py1-py0,hi+1-z1,V(px0,py0,z1)))
    s=s.cut(cq.Solid.makeBox(px2-px1,py1-py0,hi+1-z2,V(px1,py0,z2))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,33,-1,(1,0,0)),cut_projection(s,0,16,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0221.step')
