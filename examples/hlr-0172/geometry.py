from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def basis(n):
 t,r,a,L=[n[k] for k in ('thickness','inner_radius','bend_angle','base_length')];a=math.radians(a)
 u=(math.cos(a),math.sin(a));norm=(-u[1],u[0]);c=(L,r+t)
 p=(c[0]+(r+t/2)*math.sin(a),c[1]-(r+t/2)*math.cos(a))
 return c,p,u,norm
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'base_length':31,'width':25,'thickness':2.2,'inner_radius':4.5,'bend_angle':32,'arm_length':50,'arm_taper_start':14,'tip_ymin':-9,'tip_ymax':5}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('base_hole1','x',11),('base_hole1','y',-5),('base_hole1','diameter',6),('base_hole2','x',23),('base_hole2','y',6),('base_hole2','diameter',8),('arm_hole','s',36),('arm_hole','y',-3),('arm_hole','diameter',7)]:
  if mutation==group+'_'+k:n[group][k]=v
 t,r,a,L,w,arm,start=[n[k] for k in ('thickness','inner_radius','bend_angle','base_length','width','arm_length','arm_taper_start')]
 c,p,u,b=basis(n);a=math.radians(a)
 def radial(q,ang):return (c[0]+q*math.sin(ang),c[1]-q*math.cos(ang))
 up=radial(r,a);lo=radial(r+t,a);endup=(up[0]+u[0]*arm,up[1]+u[1]*arm);endlo=(lo[0]+u[0]*arm,lo[1]+u[1]*arm)
 # XZ normal -Y; extruding from +w/2 covers symmetric base width.
 wp=cq.Workplane(cq.Plane(origin=(0,w/2,0),xDir=(1,0,0),normal=(0,-1,0)))
 solid=wp.moveTo(0,t).lineTo(L,t).threePointArc(radial(r,a/2),up).lineTo(*endup).lineTo(*endlo).lineTo(*lo).threePointArc(radial(r+t,a/2),(L,0)).lineTo(0,0).close().extrude(w).val()
 normal=cq.Vector(b[0],0,b[1]);origin=cq.Vector(p[0],0,p[1])-normal*(t/2+1);plane=cq.Plane(origin=origin,xDir=(u[0],0,u[1]),normal=normal)
 # Y axis of this plane is +Y. Remove two tapered side wedges; no material added.
 for side,yend in ((1,n['tip_ymax']),(-1,n['tip_ymin'])):
  y=side*w/2;far=side*(w+6);s2=arm+1;yy=y+(yend-y)*(s2-start)/(arm-start)
  wedge=cq.Workplane(plane).polyline([(start,y),(s2,yy),(s2,far),(start,far)]).close().extrude(t+2).val();solid=solid.cut(wedge)
 for group in ('base_hole1','base_hole2'):
  q=n[group];solid=solid.cut(cq.Solid.makeCylinder(q['diameter']/2,t+2,cq.Vector(q['x'],q['y'],-1)))
 q=n['arm_hole'];solid=solid.cut(cq.Solid.makeCylinder(q['diameter']/2,t+2,origin+cq.Vector(q['s']*u[0],q['y'],q['s']*u[1]),normal))
 solid=solid.clean();assert solid.isValid() and len(solid.Solids())==1
 cq.exporters.export(solid,str(path));return solid
def views(s):
 _,_,u,b=basis(R['nominal'])
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,-2,-1,(1,0,0)),hlr(s,(b[0],0,b[1]),(u[0],0,u[1]))
if __name__=='__main__':model(ROOT/'SPURV-0172.step')
