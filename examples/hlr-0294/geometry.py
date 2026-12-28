import math
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops,sample
V=cq.Vector;ROOT=Path(__file__).parent

def profile(p,t,b,r=4,height=28):
 u=t.cross(b);a=p-b*r;c=p+b*r;d=c+u*height;e=a+u*height
 return cq.Wire.assembleEdges([cq.Edge.makeThreePointArc(a,p-u*r,c),cq.Edge.makeLine(c,d),cq.Edge.makeLine(d,e),cq.Edge.makeLine(e,a)])
def rect(x,y,z,dx,dy,dz):return cq.Solid.makeBox(dx,dy,dz,V(x,y,z))
def path(m=None):
 r1=21 if m=='radius1' else 20;r2=21 if m=='radius2' else 20;ang=math.radians(32 if m=='angle2' else 30)
 p0=V(-1,22.5 if m=='shift_path' else 22,25);t0=V(1,0,0);b0=V(0,1,0);p1=p0+t0*31
 p2=p1+V(r1,r1,0);t1=V(0,1,0);b1=V(-1,0,0);p3=p2+t1*13
 v=V(0,0,1 if m=='reverse_bend' else -1);n=t1.cross(v);p4=p3+t1*(r2*math.sin(ang))+v*(r2*(1-math.cos(ang)));t2=t1*math.cos(ang)+v*math.sin(ang);p5=p4+t2*15
 return (p0,p1,p2,p3,p4,p5),(t0,t1,t2),(b0,b1,b1),(r1,r2),ang,v,n

def make_model(pathout,m=None):
 pp,tt,bb,rr,ang,v,n=path(m);p0,p1,p2,p3,p4,p5=pp;t0,t1,t2=tt;b0,b1,b2=bb;r1,r2=rr
 rad=4.4 if m=='radius_bottom' else 4
 def straight(p,t,b,l,r=rad):return cq.Solid.extrudeLinear(profile(p,t,b,r),[],t*l)
 c1=p1+b0*r1;c2=p3+v*r2
 cutters=[straight(p0,t0,b0,31),cq.Solid.revolve(profile(p1,t0,b0,rad),[],90,c1,c1+V(0,0,1)),straight(p2,t1,b1,13),cq.Solid.revolve(profile(p3,t1,b1,rad,12 if m=='reverse_bend' else 28),[],math.degrees(ang),c2,c2+n),straight(p4,t2,b2,15)]
 if m=='omit_bend':cutters.pop(3)
 c=cutters[0]
 for q in cutters[1:]:c=c.fuse(q)
 assert c.isValid()
 box=rect(0,0,0,100,100,30)
 cavity=rect(39,76 if m!='disconnected' else 88,8,22,10 if m!='disconnected' else 4,24).fuse(rect(39,86 if m!='disconnected' else 92,12 if m!='step_depth' else 14,22,8 if m!='disconnected' else 4,20))
 other=rect(70 if m!='join_both' else 53,55,18 if m!='pocket_depth' else 17,20,20,15)
 s=box.cut(c).cut(cavity).cut(other).clean()
 if m=='fill_floor':s=s.fuse(rect(10,18,21,5,8,1)).clean()
 assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(pathout),exportType='STEP')

def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,0,15,1,(0,1,0)),cut_projection(s,0,50,1,(0,1,0)),cut_projection(s,1,64,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0294.step')
