"""Civilian milling shoe, semicircular end and angled blind pocket."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector;cos=math.cos;sin=math.sin;rad=math.radians
def slotxy(first,ang,length):
    a=first;u=(cos(rad(ang)),sin(rad(ang)));v=(-u[1],u[0])
    b=(a[0]+length*u[0],a[1]+length*u[1]);return a,b,u,v
def cyl(r,z0,z1,x,y):return cq.Solid.makeCylinder(r,z1-z0,V(x,y,z0))
def shape(m=None):
    s=cq.Solid.makeBox(75,50,20).fuse(cyl(25,0,20,75,25))
    for h in R['holes']:
        x,y=h['xy'];x+=1 if m=='hole_shift' and h['id']=='2' else 0
        dia=h['diameter_mm']+(1 if m=='hole_diameter' and h['id']=='1' else 0)
        s=s.cut(cyl(dia/2,-1,21,x,y))
        if h['id']=='3':s=s.cut(cyl(9,15 if m!='cb_depth' else 16,21,x,y))
    first=(39,15) if m=='slot_shift' else (38,15)
    angle=31 if m=='slot_angle' else 30
    a,b,u,v=slotxy(first,angle,24 if m!='slot_length' else 23)
    w=4 if m!='slot_width' else 4.5;z=14 if m!='slot_depth' else 15
    pts=[(x+k*w*v[0],y+k*w*v[1]) for (x,y),k in ((a,-1),(b,-1),(b,1),(a,1))]
    pocket=cq.Workplane("XY",origin=(0,0,z)).polyline(pts).close().extrude(21-z).val()
    pocket=pocket.fuse(cyl(w,z,21,*a)).fuse(cyl(w,z,21,*b))
    return s.cut(pocket).clean()
def make_model(path,m=None):cq.exporters.export(shape(m),str(path),exportType='STEP')
def views(s):
    a,b,u,v=slotxy((38,15),30,24)
    rot=s.rotate(V(0,0,0),V(0,0,1),-30)
    by=a[0]*v[0]+a[1]*v[1]
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,25,-1,(1,0,0)),cut_projection(rot,1,by,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0091.step')
