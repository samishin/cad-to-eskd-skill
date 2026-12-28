"""Actual XCAF, BRep contacts including real tangent line sections, independent halfspace volumes."""
import math,json,hashlib
from pathlib import Path
from itertools import combinations
import cadquery as cq
from geometry import ROOT,R,read_occurrences,views,xy,V,closed_loops
from assembly_intake import read_inventory
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
REQHASH=hashlib.sha256((ROOT/'requirements.json').read_bytes()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.0004):return abs(a-b)<t
def check_requirements(r):
 assert r['manufacturing_release_allowed'] is False
 assert r['sector']=={'angle_deg':[0,90],'base_radii_mm':[18,110],'base_z_mm':[0,8],'tracks':[{'address':'Д1','radii_mm':[35,45],'z_mm':[8,18]},{'address':'Д2','radii_mm':[74,84],'z_mm':[8,28]}]}
 assert r['stations']==[{'address':'С1','radius_mm':55,'azimuth_deg':30,'roller_z_mm':[11,17],'spacer_height_mm':3,'axle_stem_height_mm':17,'track':'Д1'},{'address':'С2','radius_mm':94,'azimuth_deg':60,'roller_z_mm':[20,26],'spacer_height_mm':12,'axle_stem_height_mm':26,'track':'Д2'}]
 assert r['roller']=={'radius_mm':10,'bore_radius_mm':4,'height_mm':6} and r['spacer']=={'outer_radius_mm':6,'bore_radius_mm':4} and r['axle']=={'stem_radius_mm':4,'head_radius_mm':6,'head_height_mm':3}
 assert [x['quantity'] for x in r['parts']]==[1,2,1,1,1,1] and [x['position'] for x in r['parts']]==list(range(1,7))
 assert all(r[k] is None for k in ('material','manufacturing_technology','working_fit_tolerance','kinematics','load_authority'))
def check_model(path,req=None):
 if req is not None:assert sha(req)==REQHASH
 check_requirements(R)
 inv=read_inventory(Path(path))
 assert (inv['root_count'],inv['unique_leaf_definition_count'],inv['expanded_leaf_occurrence_count'],inv['expanded_leaf_solid_count'])==(1,6,7,7),'XCAF hierarchy/count'
 a,d=read_occurrences(path)
 p1=xy(55,30);p2=xy(94,60)
 secvol=math.pi/4*((110**2-18**2)*8+(45**2-35**2)*10+(84**2-74**2)*20)-2*math.pi*16*8
 rv=math.pi*(100-16)*6;av=lambda h:math.pi*(16*h+36*3);sv=lambda h:math.pi*20*h
 vals={'P1_SECTOR':((0,0,0),secvol,28),'P2_ROLLER_1':((*p1,11),rv,17),'P2_ROLLER_2':((*p2,20),rv,26),'P3_AXLE_1':((*p1,0),av(17),20),'P4_AXLE_2':((*p2,0),av(26),29),'P5_SPACER_1':((*p1,8),sv(3),11),'P6_SPACER_2':((*p2,8),sv(12),20)}
 assert set(d)==set(vals)
 leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
 assert set(leaves)==set(vals) and len({tuple(q['address_xcaf']) for q in leaves.values()})==7
 defs={};actual_surfaces={}
 for n,(pos,vol,zmax) in vals.items():
  sh=d[n];assert sh.isValid() and len(sh.Solids())==1 and near(sh.Volume(),vol),('actual volume',n,sh.Volume(),vol)
  bb=sh.BoundingBox();assert near(bb.zmin,pos[2]) and near(bb.zmax,zmax)
  mat=leaves[n]['world_matrix_mm'];assert all(near(mat[i][j],(int(i==j) if j<3 or i==3 else pos[i])) for i in range(4) for j in range(4)),('XCAF transform',n,mat,pos)
  defs.setdefault(leaves[n]['definition_label'],[]).append(n[:2])
  cyl=[]
  for f in sh.Faces():
   if f.geomType()!='CYLINDER':continue
   c=f._geomAdaptor().Cylinder();o=c.Axis().Location();axis=c.Axis().Direction();b0=f.BoundingBox()
   assert near(abs(axis.Z()),1)
   cyl.append([c.Radius(),o.X(),o.Y(),b0.zmin,b0.zmax])
  if n=='P1_SECTOR':
   ex=[[18,0,0,0,8],[110,0,0,0,8],[35,0,0,8,18],[45,0,0,8,18],[74,0,0,8,28],[84,0,0,8,28],[4,*p1,0,8],[4,*p2,0,8]]
  elif n.startswith('P2'):ex=[[4,*pos[:2],pos[2],zmax],[10,*pos[:2],pos[2],zmax]]
  elif n.startswith(('P3','P4')):ex=[[4,*pos[:2],0,zmax-3],[6,*pos[:2],zmax-3,zmax]]
  else:ex=[[4,*pos[:2],8,zmax],[6,*pos[:2],8,zmax]]
  assert len(cyl)==len(ex)
  for q in ex:assert len([v for v in cyl if all(near(x,y) for x,y in zip(v,q))])==1,('actual analytic cylinder',n,q,cyl)
  actual_surfaces[n]=cyl
 assert sorted(defs.values())==[['P1'],['P2','P2'],['P3'],['P4'],['P5'],['P6']]
 # Physical contact area, line-contact pairs independently found by face section. All21 parts pairs zero volume.
 plane_expected={};cyl_expected={}
 for i,(roll,ax,sp,h) in enumerate([('P2_ROLLER_1','P3_AXLE_1','P5_SPACER_1',3),('P2_ROLLER_2','P4_AXLE_2','P6_SPACER_2',12)]):
  for pair in [('P1_SECTOR',sp),(roll,ax),(roll,sp)]:plane_expected[frozenset(pair)]=math.pi*20
  for pair,height in [(('P1_SECTOR',ax),8),((roll,ax),6),((sp,ax),h)]:cyl_expected[frozenset(pair)]=math.pi*8*height
 pair_results=[]
 for n,m in combinations(vals,2):
  s,t=d[n],d[m];vol=s.intersect(t).Volume();assert vol<1e-6,('actual interpart volume overlap',n,m,vol)
  pa=sum(f.intersect(g).Area() for f in s.Faces() if f.geomType()=='PLANE' for g in t.Faces() if g.geomType()=='PLANE')
  ca=sum(f.intersect(g).Area() for f in s.Faces() if f.geomType()=='CYLINDER' for g in t.Faces() if g.geomType()=='CYLINDER')
  key=frozenset((n,m));dist=s.distance(t);exp=plane_expected.get(key,0);exc=cyl_expected.get(key,0)
  assert near(pa,exp) and near(ca,exc),('actual face contact',n,m,pa,ca,exp,exc)
  tangent=key in [frozenset(('P1_SECTOR','P2_ROLLER_1')),frozenset(('P1_SECTOR','P2_ROLLER_2'))]
  assert (dist<1e-5 if exp or exc or tangent else dist>0.5),('actual pair clearance',n,m,dist)
  pair_results.append({'pair':[n,m],'volume_intersection_mm3':vol,'planar_contact_mm2':pa,'cylindrical_contact_mm2':ca,'distance_mm':dist})
 line=[];probes=0
 for i,(track,az,lo,hi) in enumerate([(45,30,11,17),(84,60,20,26)],1):
  rr=d['P2_ROLLER_'+str(i)]
  tr=next(f for f in d['P1_SECTOR'].Faces() if f.geomType()=='CYLINDER' and near(f._geomAdaptor().Cylinder().Radius(),track))
  ro=next(f for f in rr.Faces() if f.geomType()=='CYLINDER' and near(f._geomAdaptor().Cylinder().Radius(),10))
  op=BRepAlgoAPI_Section(tr.wrapped,ro.wrapped,False);op.Build();assert op.IsDone()
  es=cq.Shape.cast(op.Shape()).Edges()
  assert len(es)==1 and es[0].geomType()=='LINE' and near(es[0].Length(),6)
  x,y=xy(track,az);c=es[0].Center();assert near(c.x,x) and near(c.y,y) and near(c.z,(lo+hi)/2)
  ux,uy=xy(1,az)
  for j in range(1,20):
   z=lo+(hi-lo)*j/20
   for sign in (-1,1):
    p=V(x+.04*sign*ux,y+.04*sign*uy,z)
    assert d['P1_SECTOR'].Solids()[0].isInside(p,1e-6)==(sign==-1) and rr.Solids()[0].isInside(p,1e-6)==(sign==1);probes+=2
  line.append({'track':'Д'+str(i),'roller':'P2_ROLLER_'+str(i),'actual_line_length_mm':es[0].Length(),'actual_center_xyz':c.toTuple()})
 # True halfspaces. Independent angular sector gross volume and bore fractions.
 g=views(a,d)
 gross=secvol+2*math.pi*16*8;hv=[]
 for i,ang in enumerate((30,60)):
  q=g[i+2];expected_secs={'P1_SECTOR','P2_ROLLER_'+str(i+1),'P3_AXLE_1' if i==0 else 'P4_AXLE_2','P5_SPACER_1' if i==0 else 'P6_SPACER_2'}
  assert set(q['sections'])==expected_secs
  for z in q['sections'].values():assert closed_loops(z['section'])
  f1=.5 if i==0 else 0;f2=1 if i==0 else .5
  vv=gross*(90-ang)/90-(f1+f2)*math.pi*16*8+f1*(rv+av(17)+sv(3))+f2*(rv+av(26)+sv(12))
  assert near(q['remaining_volume'],vv),('actual halfspace',ang,q['remaining_volume'],vv)
  hv.append(q['remaining_volume'])
 return a,d,{'step_sha256':sha(path),'unique_definitions':6,'leaf_occurrences':7,'actual_surfaces':actual_surfaces,'all_21_pair_results':pair_results,'track_tangent_line_contacts':line,'boundary_probes':probes,'actual_halfspace_volumes_mm3':hv,'manufacturing_release_allowed':False}
if __name__=='__main__':print(check_model(ROOT/'SPURV-0283.step')[2])
