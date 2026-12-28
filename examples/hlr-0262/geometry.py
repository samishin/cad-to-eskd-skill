from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pt(r,a,z=0):return V(r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),z)
def profile(mut=None):
    centers=list(range(-105,106,30));rr=[48,48,42,42,48,48];aa=[-15,-9,-4,4,9,15]
    pts=[]
    for i,c in enumerate(centers):
        a=aa.copy();r=rr.copy()
        if mut=='tooth_missing' and i==5:r[2]=r[3]=48
        if mut=='tip_radius' and i==2:r[2]=r[3]=42.5
        if mut=='tip_width' and i==3:a[2]=-5;a[3]=5
        if mut=='tooth_phase' and i==4:a[1]+=1;a[2]+=1;a[3]+=1;a[4]+=1
        if mut=='wrong_side' and i==4:r[2]=r[3]=50
        if mut=='root_radius' and i==1:r[1]=r[4]=48.5
        if mut=='swapped_tooth' and i in (0,7):a[1 if i==0 else 4]+=2 if i==0 else -2
        if mut=='sector_start' and i==0:a[0]=-14
        if mut=='sector_end' and i==7:a[-1]=14
        for j,(d,k) in enumerate(zip(a,r)):
            if i and not j:continue
            pts.append(pt(k,c+d))
    return pts
def ring(radius,z,h,mut=None):
    p=[V(q.x,q.y,z) for q in profile(mut)];a0=math.degrees(math.atan2(p[0].y,p[0].x));a1=math.degrees(math.atan2(p[-1].y,p[-1].x))
    edges=[cq.Edge.makeLine(p[i],p[i+1]) for i in range(len(p)-1)]
    if mut=='arc_flank':
        i=21;mid=(p[i]+p[i+1])*.5;bulge=mid.normalized()*.4;bulge=V(bulge.x,bulge.y,0)
        edges[i]=cq.Edge.makeThreePointArc(p[i],mid+bulge,p[i+1])
    edges += [cq.Edge.makeLine(p[-1],pt(radius,a1,z)),cq.Edge.makeThreePointArc(pt(radius,a1,z),pt(radius,0,z),pt(radius,a0,z)),cq.Edge.makeLine(pt(radius,a0,z),p[0])]
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],V(0,0,h))
def make_model(path,mut=None):
    h=6.5 if mut=='step_height' else 6;H=18.5 if mut=='height' else 18;R1=64.5 if mut=='lower_radius' else 64;R2=60.5 if mut=='upper_radius' else 60
    s=ring(R1,0,h,mut).fuse(ring(R2,h,H-h,mut)).clean()
    if mut=='full_circle':s=s.fuse(cq.Solid.makeCylinder(60,18).cut(cq.Solid.makeCylinder(48,18))).clean()
    for i,a in enumerate((-90,0,90)):
        if mut=='hole_missing' and i==0:continue
        p=pt(54.5 if mut=='hole_radius' and i==0 else 54,a+2 if mut=='hole_phase' and i==1 else a)
        r=3.5 if mut=='hole_diameter' and i==2 else 3
        z=3 if mut=='hole_blind' and i==0 else -1
        s=s.cut(cq.Solid.makeCylinder(r,H+2,V(p.x,p.y,z)))
    if mut=='extra_hole':s=s.cut(cq.Solid.makeCylinder(1,20,pt(54,45,-1)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0262.step')
