"""Independent actual smooth BRep; thread metadata separately fixed, not inferred."""
import math
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder,GeomAbs_Cone,GeomAbs_Plane
from geometry import R
def pos(p):return (p.X(),p.Y(),p.Z())
def close(a,b,t=.00004):return abs(a-b)<t
def axis_xy(a,d):
 assert close(abs(d[2]),1) and close(d[0],0) and close(d[1],0),'not axial surface'
 return a[:2]
def audit_model(path):
 s=cq.importers.importStep(str(path)).val()
 assert s.isValid() and len(s.Solids())==1
 bb=s.BoundingBox();assert all(close(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,90,0,55,0,24)))
 rows=[]
 for f in s.Faces():
  surf=BRepAdaptor_Surface(f.wrapped);t=surf.GetType();b=f.BoundingBox()
  if t==GeomAbs_Cylinder:
   c=surf.Cylinder();z=axis_xy(pos(c.Axis().Location()),pos(c.Axis().Direction()))
   rows.append({'kind':'cyl','xy':z,'radius':c.Radius(),'z_low':b.zmin,'z_high':b.zmax})
  elif t==GeomAbs_Cone:
   c=surf.Cone();z=axis_xy(pos(c.Axis().Location()),pos(c.Axis().Direction()))
   a=pos(c.Axis().Location());d=pos(c.Axis().Direction());angle=abs(c.SemiAngle())
   radius=lambda h:abs(c.RefRadius()+((h-a[2])/d[2])*math.tan(c.SemiAngle()))
   rows.append({'kind':'cone','xy':z,'angle':math.degrees(angle)*2,'z_low':b.zmin,'z_high':b.zmax,'r_low':radius(b.zmin),'r_high':radius(b.zmax)})
  else:assert t==GeomAbs_Plane,'unexpected surface class'
 actual=[];expected_volume=90*55*24;probes=0
 # Independently defined explicit expected dimensions: no inference of thread.
 e={
 'H5':([(4.5,0,24)],[]),
 'H6':([(3.5,10,23)],[(118,10-3.5/math.tan(math.radians(59)),10,0,3.5),(90,23,24,3.5,4.5)]),
 'H7':([(5.5,12,24)],[(118,12-5.5/math.tan(math.radians(59)),12,0,5.5)]),
 'H8':([(4.5,0,21.5)],[(90,21.5,24,4.5,7)]),
 'H9':([(3,0,19),(6,22,24)],[(90,19,22,3,6)])}
 for q in R['holes']:
  id=q['id'];xy=q['center_mm'];exp,cones=e[id]
  def find(kind):return sorted([x for x in rows if x['kind']==kind and math.dist(x['xy'],xy)<.00004],key=lambda q:q['z_low'])
  cs,ks=find('cyl'),find('cone')
  assert len(cs)==len(exp) and len(ks)==len(cones),('addressed surface count',id)
  for c,v in zip(cs,exp):
   assert all(close(c[k],n) for k,n in zip(('radius','z_low','z_high'),v)),('actual cylinder',id,c,v)
   expected_volume-=math.pi*v[0]**2*(v[2]-v[1])
  for c,v in zip(ks,cones):
   assert all(close(c[k],n) for k,n in zip(('angle','z_low','z_high','r_low','r_high'),v)),('actual cone',id,c,v)
   _,lo,hi,rlo,rhi=v;expected_volume-=math.pi*(hi-lo)*(rlo*rlo+rlo*rhi+rhi*rhi)/3
  for z in (0.25,4.5,8.5,10.5,12.5,15.5,17.5,19.5,21.75,22.5,23.5):
   rr=None
   for rad,lo,hi in exp:
    if lo<z<hi:rr=rad
   for _,lo,hi,rlo,rhi in cones:
    if lo<z<hi:rr=rlo+(rhi-rlo)*(z-lo)/(hi-lo)
   if rr is None:
    assert s.isInside(cq.Vector(*xy,z),1e-6),'blind floor lost';probes+=1
   else:
    for a in (0,math.pi/2,math.pi,3*math.pi/2):
     for radius,material in ((rr*.45,False),(rr+.3,True)):
      p=cq.Vector(xy[0]+radius*math.cos(a),xy[1]+radius*math.sin(a),z)
      assert s.isInside(p,1e-6)==material,('material probe',id,z,radius);probes+=1
  actual.append({'id':id,'type':q['type'],'center_mm':xy,'cylinders':cs,'cones':ks})
 assert len(rows)==sum(len(q['cylinders'])+len(q['cones']) for q in actual),'unassigned hole surface'
 assert close(s.Volume(),expected_volume,.0006),('volume',s.Volume(),expected_volume)
 assert len(s.Faces())==17,'unexpected plane/cavity topology'
 return s,{'holes':actual,'solid_count':1,'volume_mm3':s.Volume(),'analytical_volume_mm3':expected_volume,'material_void_probes':probes,'actual_reimported':True,'helical_thread_present':False}
