from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def vec(a):a=math.radians(a);return (math.cos(a),math.sin(a))
def add(p,v,l=1):return (p[0]+l*v[0],p[1]+l*v[1])
def radial(c,r,a):return add(c,vec(a),r)
def basis(n):
 t,lm,wm,hm,r1,r2,a1,a2=[n[k] for k in ('thickness','low_pad','web','high_pad','r1','r2','a1','a2')]
 c1=(lm,r1+t);p1=radial(c1,r1+t/2,a1-90);p2=add(p1,vec(a1),wm)
 c2=add(p2,vec(a1-90),r2+t/2);p3=radial(c2,r2+t/2,90+a1-a2)
 return c1,c2,p1,p2,p3
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':101,'thickness':2.8,'low_pad':29,'web':35,'high_pad':23,'r1':4,'r2':6,'a1':50,'a2':40}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('low_hole','x',20),('low_hole','u',15),('low_hole','diameter',7),('high_hole','x',78),('high_hole','u',13),('high_hole','diameter',9),('web_slot','x',54),('web_slot','s',25),('web_slot','length',18),('web_slot','width',6),('web_notch','length',13),('web_notch','s',15),('web_notch','width',9),('web_notch','start_x',88)]:
  if mutation==group+'_'+k:n[group][k]=v
 L,t,lm,wm,hm,r1,r2,a1,a2=[n[k] for k in ('length','thickness','low_pad','web','high_pad','r1','r2','a1','a2')]
 c1,c2,p1,p2,p3=basis(n);a3=a1-a2;upper1=radial(c1,r1,a1-90);lower1=radial(c1,r1+t,a1-90)
 upper2=radial(c2,r2+t,a1+90);lower2=radial(c2,r2,a1+90);upper3=radial(c2,r2+t,a3+90);lower3=radial(c2,r2,a3+90)
 ue=add(upper3,vec(a3),hm);le=add(lower3,vec(a3),hm)
 w=cq.Workplane('YZ').moveTo(0,t).lineTo(lm,t).threePointArc(radial(c1,r1,a1/2-90),upper1).lineTo(*upper2).threePointArc(radial(c2,r2+t,90+a1-a2/2),upper3).lineTo(*ue).lineTo(*le).lineTo(*lower3).threePointArc(radial(c2,r2,90+a1-a2/2),lower2).lineTo(*lower1).threePointArc(radial(c1,r1+t,a1/2-90),(lm,0)).lineTo(0,0).close()
 s=w.extrude(L).val()
 q=n['low_hole'];s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,t+2,cq.Vector(q['x'],q['u'],-1)))
 q=n['high_hole'];yz=add(p3,vec(a3),q['u']);dy,dz=vec(a3+90);s=s.cut(cq.Solid.makeCylinder(q['diameter']/2,t+4,cq.Vector(q['x'],yz[0]-dy*(t/2+2),yz[1]-dz*(t/2+2)),cq.Vector(0,dy,dz)))
 dy,dz=vec(a1+90);normal=cq.Vector(0,dy,dz)
 for key in ('web_slot','web_notch'):
  q=n[key];yz=add(p1,vec(a1),q['s'])
  if key=='web_slot':x=q['x'];length=q['length']
  else:
   x=q['start_x']+q['length']/2+(-.5 if q['start_x']==0 else .5);length=q['length']+1
  origin=cq.Vector(x,yz[0],yz[1])-normal*(t/2+2);plane=cq.Plane(origin=origin,xDir=cq.Vector(1,0,0),normal=normal)
  tool=(cq.Workplane(plane).slot2D(length,q['width']) if key=='web_slot' else cq.Workplane(plane).rect(length,q['width'])).extrude(t+4).val()
  s=s.cut(tool)
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path));return s
def views(s):
 theta=math.pi/4;normal=(0,-math.sin(theta),math.cos(theta))
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,52,1,(0,1,0)),cut_projection(s,0,8,1,(0,1,0)),hlr(s,normal,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0168.step')
