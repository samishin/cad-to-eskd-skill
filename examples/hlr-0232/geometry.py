from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    r=56 if mut!='diameter' else 56.5;h=36 if mut!='thickness' else 36.5
    c=1 if mut!='chamfer' else 1.5
    s=cq.Solid.makeCone(r-c,r,c,V(0,0,0)).fuse(cq.Solid.makeCylinder(r,h-2*c,V(0,0,c))).fuse(cq.Solid.makeCone(r,r-c,c,V(0,0,h-c)))
    x,y=8,-4
    if mut=='pass_x':x+=.5
    if mut=='pass_y':y+=.5
    a,b,k=14,9,2
    if mut=='pass_width':a+=.5
    if mut=='pass_height':b+=.5
    if mut=='pass_corner':k+=.5
    pts=[(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]
    pp=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x+i,y+j,-1) for i,j in pts],close=True),[],V(0,0,h+2))
    s=s.cut(pp)
    for row in R['holes']:
        i=row['id'];theta=row['angle_deg'];rr=row['r'];diam=row['diameter'];dep=row['depth']
        if mut=='P2_angle' and i=='P2':theta+=1
        if mut=='Q1_radius' and i=='Q1':rr+=.5
        if mut=='P1_depth' and i=='P1':dep+=.5
        if mut=='Q2_depth' and i=='Q2':dep+=.5
        if mut=='P3_diameter' and i=='P3':diam+=.5
        if mut=='Q1_through' and i=='Q1':dep=h
        if mut=='swap_depth' and i in ('P1','P3'):dep=14 if i=='P1' else 10
        x,y=rr*math.cos(math.radians(theta)),rr*math.sin(math.radians(theta))
        front=row['side']=='z36'
        if mut=='wrong_side' and i=='Q2':front=True
        if mut=='missing_Q2' and i=='Q2':continue
        s=s.cut(cq.Solid.makeCylinder(diam/2,dep,V(x,y,h if front else 0),V(0,0,-1 if front else 1)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    # First-angle projection: view from +Z (right end) placed left of main view; -Z placed right.
    ends=[hlr(s,(0,0,1),(0,1,0)),hlr(s,(0,0,-1),(0,-1,0))]
    side=hlr(s,(0,-1,0),(0,0,1))
    cuts=[]
    for row in R['holes']:
        # Rotate actual solid (no fabricated outlines) into section coordinate system.
        t=s.rotate(V(0,0,0),V(0,0,1),-row['angle_deg'])
        cuts.append(cut_projection(t,1,0,-1,(1,0,0)))
    return ends,side,cuts
if __name__=='__main__':make_model(ROOT/'SPURV-0232.step')
