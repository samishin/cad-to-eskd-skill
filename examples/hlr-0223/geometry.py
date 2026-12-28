from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    l,w,h,c=90,48,26,1;data=[list(x) for x in [(24,14,6,30,1),(68,34,5,45,-1)]]
    if mut=='length':l+=.5
    if mut=='width':w+=.5
    if mut=='height':h+=.5
    if mut=='chamfer':c+=.5
    for i,tag in enumerate(('A','B')):
        row=data[i]
        if mut==tag+'_x':row[0]+=.5
        if mut==tag+'_y':row[1]+=.5
        if mut==tag+'_diameter':row[2]+=.5
        if mut==tag+'_angle':row[3]+=1
        if mut==tag+'_direction':row[4]*=-1
    outline=[(0,0),(l,0),(l,h),(c,h),(0,h-c)]
    s=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,0,z) for x,z in outline],close=True),[],V(0,w,0))
    for x,y,r,angle,sign in data:
        t=math.radians(angle);v=V(sign*math.sin(t),0,-math.cos(t));p=V(x,y,h)
        s=s.cut(cq.Solid.makeCylinder(r,h/math.cos(t)+20,p-v*10,v)).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,14,-1,(1,0,0)),cut_projection(s,1,34,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0223.step')
