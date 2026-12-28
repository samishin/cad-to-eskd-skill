from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pt(r,a,z=0):return V(r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),z)
def points(z,scale=1,mut=None,upper=False):
    pp=[]
    for i,c in enumerate((15,75,135,195,255,315)):
        aa=[-30,-15,-7,7,15,30];rr=[30,30,24,24,30,30]
        if mut=='tooth_missing' and i==2:rr[2]=rr[3]=30
        if mut=='root_radius' and i==1:rr[1]=31
        if mut=='tip_radius' and i==3:rr[2]=rr[3]=25
        if mut=='tip_angle' and i==4:aa[2]=-8;aa[3]=8
        if mut=='phase':c+=2
        if mut=='upper_phase' and upper:c+=2
        if mut=='tooth_phase' and i==3:aa[1]+=2;aa[2]+=2;aa[3]+=2;aa[4]+=2
        if mut=='wrong_side' and i==3:rr[2]=rr[3]=32
        if mut=='equal_radii':rr=[30]*6
        for j,(a,r) in enumerate(zip(aa,rr)):
            if (i and j==0) or (i==5 and j==5):continue
            pp.append(pt(r*scale,c+a,z))
    return pp
def face(pts):return cq.Face.makeFromWires(cq.Wire.makePolygon(pts,close=True))
def frustum(z0,z1,scale,mut=None):
    a=points(z0,1,mut);b=points(z1,scale,mut,True);n=len(a)
    if mut=='upper_phase':
        sides=[f for i in range(n) for f in (face([a[i],a[(i+1)%n],b[i]]),face([a[(i+1)%n],b[(i+1)%n],b[i]]))]
    else:sides=[face([a[i],a[(i+1)%n],b[(i+1)%n],b[i]]) for i in range(n)]
    return cq.Solid.makeSolid(cq.Shell.makeShell([face(a[::-1]),face(b)]+sides))
def make_model(path,mut=None):
    H=42.5 if mut=='height' else 42;z=6.5 if mut=='counterbore_depth' else 6
    scale=1 if mut=='equal_sections' else (.7 if mut=='taper' else 2/3)
    s=cq.Solid.makeCylinder(42.5 if mut=='outer_radius' else 42,H)
    x=37 if mut=='flat_offset' else 38
    if mut!='flat_missing':s=s.cut(cq.Solid.makeBox(20,100,H+2,V(x,-50,-1)))
    s=s.cut(cq.Solid.makeCylinder(34.5 if mut=='counterbore_radius' else 34,z))
    cut=frustum(z,H,scale,mut);s=s.cut(cut).clean()
    if mut=='extra_hole':s=s.cut(cq.Solid.makeCylinder(2,H,V(-36,0,0))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,15,1,(1,0,0)),cut_projection(s,2,33,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0264.step')
