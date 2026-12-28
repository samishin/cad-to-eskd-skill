from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,closed_loops,sample
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def points(m=None):
    l1=35.5 if m=='length1' else 35;l2=45.5 if m=='length2' else 45;l3=30.5 if m=='length3' else 30
    r1=25.5 if m=='radius1' else 25;r2=18.5 if m=='radius2' else 18
    a1=math.radians(88 if m=='angle1' else 90);a2=math.radians(58 if m=='angle2' else 60)
    t0=V(1,0,0);v1=V(0,1,0);p0=V(0,0,0);p1=p0+t0*l1;c1=p1+v1*r1
    p2=p1+t0*(r1*math.sin(a1))+v1*(r1*(1-math.cos(a1)));t1=t0*math.cos(a1)+v1*math.sin(a1)
    p3=p2+t1*l2
    v2=V(0,0,-1) if m=='mirror_second' else V(0,0,1)
    if m=='plane_tilt':
        th=math.radians(15);v2=v2*math.cos(th)+t1.cross(v2)*math.sin(th)
    c2=p3+v2*r2
    p4=p3+t1*(r2*math.sin(a2))+v2*(r2*(1-math.cos(a2)));t2=t1*math.cos(a2)+v2*math.sin(a2);p5=p4+t2*l3
    return (p0,p1,p2,p3,p4,p5),(t0,t1,t2),(v1,v2),(c1,c2),(l1,l2,l3),(r1,r2),(a1,a2)
def straight(p,t,l,ro,ri):
 return cq.Solid.makeCylinder(ro,l,p,t).cut(cq.Solid.makeCylinder(ri,l,p,t))
def bend(p,t,v,r,a,ro,ri):
 c=p+v*r;n=t.cross(v)
 wo=cq.Wire.makeCircle(ro,p,t);wi=cq.Wire.makeCircle(ri,p,t)
 return cq.Solid.revolve(wo,[wi],math.degrees(a),c,c+n)
def make_model(path,m=None):
    pp,tt,vv,cc,ll,rr,aa=points(m)
    ro=6.25 if m=='outer_d' else 6;ri=4.25 if m=='wall_wrong' else 4
    p0,p1,p2,p3,p4,p5=pp;t0,t1,t2=tt;v1,v2=vv
    s=straight(p0,t0,ll[0],ro,ri)
    s=s.fuse(bend(p1,t0,v1,rr[0],aa[0],ro,ri))
    s=s.fuse(straight(p2,t1,ll[1],ro,ri))
    s=s.fuse(bend(p3,t1,v2,rr[1],aa[1],ro,ri-.3 if m=='local_bend_wall' else ri))
    if m!='missing_end':
        p=p4+t2*.4 if m=='gap_end' else p4
        s=s.fuse(straight(p,t2,ll[2]-(.4 if m=='gap_end' else 0),ro,ri))
    if m=='blocked_bore':
        s=s.fuse(cq.Solid.makeCylinder(ri,1,p2+t1*15,t1))
    if m=='extra_hole':
        s=s.cut(cq.Solid.makeCylinder(1,16,V(17,0,-8),V(0,0,1)))
    s=s.clean();assert s.isValid()
    cq.exporters.export(s,str(path),exportType='STEP')
def normal_section(s,origin,normal,xdir):
    n=V(*normal);x=V(*xdir);y=n.cross(x);o=V(*origin)
    assert abs(n.Length-1)<1e-8 and abs(x.Length-1)<1e-8 and abs(n.dot(x))<1e-8
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*o.toTuple()),gp_Dir(*n.toTuple())),False);op.Build();assert op.IsDone()
    edges=cq.Shape.cast(op.Shape()).Edges();assert edges
    sec=[[( (p-o).dot(x),(p-o).dot(y) ) for p in sample(e)] for e in edges]
    return {'section':sec,'normal':normal,'origin':origin,'xdir':xdir,'actual_edges':edges}
def views(s):
 p,tt,vv,c,ll,rr,aa=points()
 p0,p1,p2,p3,p4,p5=p;t0,t1,t2=tt;v1,v2=vv
 # Actual local normal sections, including an oblique plane through the bend at 30 degrees.
 oB=p3+t1*(18*.5)+v2*(18*(1-math.sqrt(3)/2));nB=t1*(math.sqrt(3)/2)+v2*.5
 oC=p4+t2*15
 return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(0,0,1),(1,0,0)),
 normal_section(s,(15,0,0),(1,0,0),(0,1,0)),normal_section(s,oB.toTuple(),nB.toTuple(),(1,0,0)),normal_section(s,oC.toTuple(),t2.toTuple(),(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0286.step')
