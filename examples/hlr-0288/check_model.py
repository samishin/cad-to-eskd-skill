"""Independent imported finished/raw BRep, four analytic draft planes, exact two stock solids."""
import math,hashlib
import cadquery as cq
from geometry import ROOT,R,read,sha,V,views,closed_loops
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from OCP.BRepAdaptor import BRepAdaptor_Surface
def check_requirements(r):
 assert r['manufacturing_release_allowed'] is False
 assert r['finished_state']=={'id':'FIN-01','lower_flange_xy_mm':[104,76],'lower_flange_z_mm':[0,6],'upper_flange_xy_mm':[94,74],'upper_flange_z_mm':[38,44]}
 assert r['raw_state']=={'id':'RAW-01','lower_flange_xy_mm':[104,76],'lower_flange_z_mm':[-2,6],'upper_flange_xy_mm':[94,74],'upper_flange_z_mm':[38,47.5]}
 assert r['common_body']=={'lower_xy_mm':[88,64],'z_mm':[6,38],'draft_angle_deg':5,'narrows_towards_positive_z':True,'draft_faces':['X+','X-','Y+','Y-']}
 assert r['common_cavity']=={'xy_mm':[50,34],'corner_R_mm':4,'through_both_states':True}
 assert r['hole_groups']==[{'address':'Н1','diameter_mm':5,'centers_xy_mm':[[-48,0],[48,0]],'flange':'lower'},{'address':'Н2','diameter_mm':5,'centers_xy_mm':[[0,-33],[0,33]],'flange':'upper'}]
 assert r['stock_lands']==[{'address':'П1','finished_plane_z_mm':0,'raw_plane_z_mm':-2,'outward_normal':[0,0,-1],'stock_mm':2},{'address':'П2','finished_plane_z_mm':44,'raw_plane_z_mm':47.5,'outward_normal':[0,0,1],'stock_mm':3.5}]
 assert r['finished_roughness']==[{'address':'П1','Ra_um':1.6,'method':'unspecified'},{'address':'П2','Ra_um':3.2,'method':'unspecified'}]
 assert r['other_roughness']=='explicitly_not_normalized' and r['flatness']=={'address':'П1','value_mm':.1,'datum':None}
 assert r['linear_deviation_mm']==.1 and r['angle_deviation_deg']==.5
 assert all(r[k] is None for k in ('material','manufacturing_technology','load_authority','casting_process'))
k=math.tan(math.radians(5))
CAV=50*34-(4-math.pi)*16
LOWAREA=104*76-CAV-2*math.pi*2.5**2
UPAREA=94*74-CAV-2*math.pi*2.5**2
BODY=88*64*32-k*(88+64)*32**2+4*k*k*32**3/3-CAV*32
def nominal_volume(z0,z1):return LOWAREA*(6-z0)+UPAREA*(z1-38)+BODY
def classifier(s):
 c=BRepClass3d_SolidClassifier(s.wrapped)
 def inside(x,y,z):
  c.Perform(gp_Pnt(x,y,z),1e-6);assert c.State() in (TopAbs_IN,TopAbs_OUT);return c.State()==TopAbs_IN
 return inside
def check_state(path,kind):
 s=read(path);z0,z1=(0,44) if kind=='FIN' else (-2,47.5)
 b=s.BoundingBox()
 assert all(abs(a-e)<1e-6 for a,e in zip([b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax],[-52,52,-38,38,z0,z1]))
 assert abs(s.Volume()-nominal_volume(z0,z1))<1e-4,('analytic state volume',kind,s.Volume(),nominal_volume(z0,z1))
 inside=classifier(s);n=0;faces=[];cyl=[];planes=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox()
  if f.geomType()=='PLANE' and abs(bb.zmin-6)<1e-6 and abs(bb.zmax-38)<1e-6:
   v=f.normalAt();p=f.Center();assert abs(v.z-math.sin(math.radians(5)))<1e-7
   axis=0 if abs(v.x)>.9 else 1;sign=1 if (v.x if axis==0 else v.y)>0 else -1
   assert abs((v.x if axis==0 else v.y)-sign*math.cos(math.radians(5)))<1e-7
   for zz in [6.2,9,16,24,32,37.8]:
    h=(44 if axis==0 else 32)-(zz-6)*k
    for other in [-20,-10,0,10,20]:
     for delta,exp in [(-.03,True),(.03,False)]:
      pos=[0.,0.,zz];pos[axis]=sign*(h+delta);pos[1-axis]=other
      assert inside(*pos)==exp,('draft actual material',kind,axis,sign,pos);n+=1
   faces.append({'axis':'X' if axis==0 else 'Y','sign':sign,'normal_xyz':v.toTuple(),'angle_deg':math.degrees(math.asin(v.z)),'center':p.toTuple(),'area':f.Area()})
  elif f.geomType()=='CYLINDER':
   c=a.Cylinder();p=c.Axis().Location();d=c.Axis().Direction();assert abs(abs(d.Z())-1)<1e-7
   cyl.append([round(c.Radius(),6),round(p.X(),6),round(p.Y(),6),round(bb.zmin,6),round(bb.zmax,6)])
  elif f.geomType()=='PLANE' and abs(bb.zmin-bb.zmax)<1e-7 and any(abs(bb.zmin-z)<1e-7 for z in (z0,z1)):
   planes.append([bb.zmin,f.Area()])
 assert {(x['axis'],x['sign']) for x in faces}=={('X',1),('X',-1),('Y',1),('Y',-1)}
 ex=[[4,x,y,z0,z1] for x in (-21,21) for y in (-13,13)]+[[2.5,x,0,z0,6] for x in (-48,48)]+[[2.5,0,y,38,z1] for y in (-33,33)]
 assert sorted(cyl)==sorted(ex),('actual cylindrical addresses',kind,cyl)
 assert len(planes)==2
 for p,e in zip(sorted(planes),[[z0,LOWAREA],[z1,UPAREA]]):assert all(abs(x-y)<1e-5 for x,y in zip(p,e)),('actual land faces',p,e)
 # Actual corner/cavity and hole witnesses across the two states.
 for zz in [z0+.2,3,7,18,31,37,41,z1-.2]:
  for x,y in [(0,0),(24.8,0),(25.2,0),(0,16.8),(0,17.2),(24,16),(24.5,16.5)]:
   dx=max(abs(x)-21,0);dy=max(abs(y)-13,0);exp=(dx*dx+dy*dy)>16
   assert inside(x,y,zz)==exp,('cavity',kind,x,y,zz,exp);n+=1
 for z,p in [(z0+.2,(-48,0)),(z0+.2,(48,0)),(z1-.2,(0,33)),(z1-.2,(0,-33))]:
  for i in range(24):
   t=i*math.pi/12
   for rr,exp in [(2.4,False),(2.6,True)]:
    x,y=p[0]+rr*math.cos(t),p[1]+rr*math.sin(t)
    assert inside(x,y,z)==exp,('hole',kind,x,y,z);n+=1
 g=views(s);loops=[closed_loops(q['section']) for q in g[3:]]
 assert all(len(q)>1 for q in loops) # hollow body plus independent hole walls
 # Actual halfspace symmetric across X/Y by authors' explicit geometry.
 assert all(abs(q['remaining_volume_mm3']-s.Volume()/2)<1e-4 for q in g[3:])
 return s,{'state':kind,'volume_mm3':s.Volume(),'actual_draft_planes':faces,'actual_cylinders':cyl,'actual_end_land_faces':planes,'actual_classification_probes':n,'actual_full_section_loops':[len(q) for q in loops],'actual_halfspace_volumes_mm3':[q['remaining_volume_mm3'] for q in g[3:]]}
def check_model(fin_path,raw_path=None):
 if raw_path is None:raw_path=ROOT/'RAW-0288.step'
 check_requirements(R)
 assert sha(fin_path)!=sha(raw_path),'state identities distinct'
 f,fr=check_state(fin_path,'FIN');r,rr=check_state(raw_path,'RAW')
 # Finished contained in raw. Difference is exactly two independent analytic land prisms.
 missing=f.cut(r).Volume();assert missing<1e-6,('finish missing in raw',missing)
 diff=r.cut(f).clean();sol=diff.Solids();assert len(sol)==2,('actual stock components',len(sol))
 expected=[(-2,0,LOWAREA*2),(44,47.5,UPAREA*3.5)]
 result=[]
 for i,(sh,(a,b,v)) in enumerate(zip(sorted(sol,key=lambda x:x.BoundingBox().zmin),expected)):
  bb=sh.BoundingBox();assert abs(bb.zmin-a)<1e-6 and abs(bb.zmax-b)<1e-6 and abs(sh.Volume()-v)<1e-4
  assert abs(sh.Volume()/(b-a)-(LOWAREA if i==0 else UPAREA))<1e-5
  result.append({'address':'П'+str(i+1),'actual_z_interval_mm':[bb.zmin,bb.zmax],'actual_stock_mm':bb.zmax-bb.zmin,'actual_volume_mm3':sh.Volume(),'analytic_volume_mm3':v})
 assert abs(diff.Volume()-(r.Volume()-f.Volume()))<1e-4 and abs(diff.Volume()-sum(q[2] for q in expected))<1e-4
 # Independently common central slab across z0..44, no concealed stock elsewhere.
 slab=cq.Solid.makeBox(110,90,44,V(-55,-45,0))
 rawcentral=r.intersect(slab).clean()
 assert abs(rawcentral.Volume()-f.Volume())<1e-4 and rawcentral.cut(f).Volume()<1e-6 and f.cut(rawcentral).Volume()<1e-6
 return f,r,{'finished_step_sha256':sha(fin_path),'raw_step_sha256':sha(raw_path),'finished':fr,'raw':rr,'finish_missing_in_raw_mm3':missing,'actual_stock_components':result,'actual_difference_volume_mm3':diff.Volume(),'actual_common_central_volume_mm3':rawcentral.Volume(),'manufacturing_release_allowed':False}
if __name__=='__main__':print(check_model(ROOT/'SPURV-0288.step',ROOT/'RAW-0288.step')[2])
