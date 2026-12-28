from pathlib import Path
import cadquery as cq, math, sys, os
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview26-corrected218/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
def box(x,y,z,a,b,c):return cq.Solid.makeBox(a,b,c,V(x,y,z))
def arc(c,r,a,b):
 return tuple((c[0]+r*math.cos(q),c[1]+r*math.sin(q)) for q in (a,(a+b)/2,b))
def rprof(h=4,r=5,f=8,t=1.5):
 th=math.acos(1-h/(2*r)); end=f+2*r*math.sin(th)
 C1=(f,-h+r);C2=(end,-r)
 top=[arc(C1,r,-math.pi/2,-math.pi/2+th),arc(C2,r,math.pi/2+th,math.pi/2)]
 low=[arc(C1,r+t,-math.pi/2,-math.pi/2+th),arc(C2,r-t,math.pi/2+th,math.pi/2)]
 return end,top,low
def wire_profile(w,top,bot,end,h,t,full):
 w=w.moveTo(0,-h) if not full else w.moveTo(-end,0)
 if full:
  for a in reversed(top):w=w.threePointArc((-a[1][0],a[1][1]),(-a[0][0],a[0][1]))
 w=w.lineTo(*top[0][0])
 for a in top:w=w.threePointArc(a[1],a[2])
 w=w.lineTo(end,-t)
 for a in reversed(bot):w=w.threePointArc(a[1],a[0])
 if full:
  w=w.lineTo(-bot[0][0][0],bot[0][0][1])
  for a in bot:w=w.threePointArc((-a[1][0],a[1][1]),(-a[2][0],a[2][1]))
 else:w=w.lineTo(0,-h-t)
 return w.close()
def capsule(x1,x2,y,r,z,t):
 return box(x1,y-r,z,x2-x1,2*r,t).fuse(cq.Solid.makeCylinder(r,t,V(x1,y,z)),cq.Solid.makeCylinder(r,t,V(x2,y,z))).clean()
def tongue(x=20,y=15,w=16,r=6,angle=30,l=16,t=1.5):
 a=math.radians(angle);c=(x,r);top=arc(c,r,-math.pi/2,-math.pi/2+a);bot=arc(c,r+t,-math.pi/2,-math.pi/2+a)
 plane=cq.Plane(origin=(0,y+w,0),xDir=(1,0,0),normal=(0,-1,0))
 te=(top[-1][0]+l*math.cos(a),top[-1][1]+l*math.sin(a))
 be=(bot[-1][0]+l*math.cos(a),bot[-1][1]+l*math.sin(a))
 q=cq.Workplane(plane).moveTo(*top[0]).threePointArc(top[1],top[2]).lineTo(*te).lineTo(*be).lineTo(*bot[2]).threePointArc(bot[1],bot[0]).close().extrude(w).val()
 return q,te,be
def body(mut=None):
 t=1.5+.1*(mut=='gauge');x=20+(mut=='tongue_x');y=15+(mut=='tongue_y');w=16+(mut=='tongue_width');r=6+.5*(mut=='tongue_R');a=30+2*(mut=='tongue_angle');l=16+(mut=='tongue_length')
 x1=80+(mut=='recess_shift');x2=110+(mut=='recess_shift')+(mut=='recess_length');cy=55+(mut=='recess_y');h=4+.3*(mut=='recess_depth');rr=5+.5*(mut=='recess_R');f=8+.5*(mut=='floor_radius')
 end,top,low=rprof(h,rr,f,t)
 base=box(0,0,-t,150+(mut=='plate_length'),90,t)
 base=base.cut(capsule(x1,x2,cy,end,-t-.5,t+1)).cut(box(x,y-1,-t-.5,26,w+2,t+1)).clean()
 # The root is deliberately the entire tongue width; two remaining side reliefs open from root to end.
 root=box(x-.1,y,-t,.1,w,t)
 # Fuse tongue into base along its one full anchored x-facing edge. Root-side side reliefs start at x.
 tong,te,be=tongue(x,y,w,r,a,l,t)
 plane=cq.Plane(origin=(x1,cy,0),xDir=(0,1,0),normal=(1,0,0))
 mid=wire_profile(cq.Workplane(plane),top,low,end,h,t,True).extrude(x2-x1).val()
 def cap(cx,side):
  pl=cq.Plane(origin=(cx,cy,0),xDir=(1,0,0),normal=(0,-1,0))
  v=wire_profile(cq.Workplane(pl),top,low,end,h,t,False).revolve(360,(0,0),(0,1)).val()
  return v.intersect(box(cx-end-1 if side<0 else cx,cy-end-1,-10,end+1,2*end+2,20))
 if mut=='tongue_lost':s=base.fuse(mid,cap(x1,-1),cap(x2,1)).clean()
 else:s=base.fuse(tong,mid,cap(x1,-1),cap(x2,1)).clean()
 if mut=='recess_puncture':s=s.cut(cq.Solid.makeCylinder(2,15,V(x1+15,cy,-10))).clean()
 if mut=='tongue_blocked':s=s.fuse(box(x+24,y,-t,2,w,t)).clean()
 assert s.isValid() and len(s.Solids())==1,(mut,len(s.Solids()),s.isValid())
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):return hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,23,-1,(1,0,0)),cut_projection(s,0,95,1,(0,1,0)),hlr(s,(0,-1,0),(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0277.step')
