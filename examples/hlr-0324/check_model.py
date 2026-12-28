"""Independent XCAF/actual cylindrical face overlaps/angle bounds/no interpenetration."""
from pathlib import Path
import math,itertools,hashlib
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from geometry import ROOT,R,sha,read_occurrences,full_cut
from assembly_intake import read_inventory
REQ='15a57f6beebf4973033d606519a28b8b14d5e506b352ec141e47b2ce3f174105'
def near(a,b,t=.0004):return abs(a-b)<t
def polar(c,r,a,z):
 t=math.radians(a);return (c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)
def cylface(sh,c,r,z):
 f=[]
 for p in sh.Faces():
  if p.geomType()!='CYLINDER':continue
  t=p._geomAdaptor().Cylinder();loc=t.Axis().Location();bb=p.BoundingBox()
  if near(t.Radius(),r) and near(loc.X(),c[0]) and near(loc.Y(),c[1]) and near(abs(t.Axis().Direction().Z()),1) and near(bb.zmin,z[0]) and near(bb.zmax,z[1]):f.append(p)
 assert len(f)==1,('unique cylinder face',c,r,z)
 return f[0]
def inside(cl,p):
 cl.Perform(gp_Pnt(*map(float,p)),1e-6);r=cl.State();assert r in (TopAbs_IN,TopAbs_OUT),('boundary',p)
 return r==TopAbs_IN
def check_model(path,req=None):
 assert sha(req or ROOT/'requirements.json')==REQ
 a,d=read_occurrences(path);assert a.name=='SPURV_0324' and set(d)=={'P1_BASE','P2_WRAP','P3_SUPPORT','P4_SECTOR'}
 inv=read_inventory(Path(path));assert inv['status']=='observed_inventory' and inv['root_count']==1 and inv['unique_leaf_definition_count']==4 and inv['expanded_leaf_occurrence_count']==4 and not inv['warnings']
 leaves={x['occurrence_name_observed']:x for x in inv['occurrences'] if x['kind']=='leaf'};assert set(leaves)==set(d)
 assert len({x['definition_label'] for x in leaves.values()})==4 and len({tuple(x['address_xcaf']) for x in leaves.values()})==4
 p={'P1_BASE':(0,0,0),'P2_WRAP':(35,40,10),'P3_SUPPORT':(100,40,4),'P4_SECTOR':(100,40,11)}
 vols={'P1_BASE':150*80*8+math.pi*15**2*22-math.pi*11**2*4,'P2_WRAP':math.pi*(20**2-15**2)*17*220/360,'P3_SUPPORT':math.pi*(11**2*4+9**2*17),'P4_SECTOR':math.pi*(14**2-9**2)*11*80/360}
 records={}
 for n,s in d.items():
  assert s.isValid() and len(s.Solids())==1 and near(s.Volume(),vols[n],.001),('volume',n,s.Volume(),vols[n])
  m=leaves[n]['world_matrix_mm'];assert all(all(near(x,y) for x,y in zip(m[i],[(1 if i==j else 0) for j in range(3)]+[p[n][i]])) for i in range(3)),('native XCAF transform',n,m)
  records[n]={'volume_mm3':s.Volume(),'analytic_volume_mm3':vols[n],'definition_label':leaves[n]['definition_label'],'address':leaves[n]['address_xcaf'],'placement_mm':p[n]}
 for n,m in itertools.combinations(d,2):assert d[n].intersect(d[m]).Volume()<1e-5,('volume overlap',n,m)
 # Actual nominal support mount contact is distinct from the two adhesive interfaces.
 mount=d['P1_BASE'].intersect(d['P3_SUPPORT']);assert mount.Volume()<1e-5
 cl={n:BRepClass3d_SolidClassifier(s.Solids()[0].wrapped) for n,s in d.items()};rows=[]
 for id,owner,wrap,C,r,ro,ang,z,sz in [('Е1','P1_BASE','P2_WRAP',(35,40),15,20,(20,240),(10,27),(8,30)),('Е2','P3_SUPPORT','P4_SECTOR',(100,40),9,14,(35,115),(11,22),(8,25))]:
  f=cylface(d[owner],C,r,sz);g=cylface(d[wrap],C,r,z);common=f.intersect(g)
  exp=math.radians(ang[1]-ang[0])*r*(z[1]-z[0]);assert len(common.Faces())==1 and near(common.Area(),exp,.001) and near(g.Area(),exp,.001),('actual cylindrical common area',id,common.Area(),exp)
  q=polar(C,r,sum(ang)/2,sum(z)/2);fn=f.normalAt(q);gn=g.normalAt(q);assert fn.dot(gn)<-.99999,('actual opposing radial normals',id,fn,gn)
  probes=0
  for t in (ang[0]-.5,ang[0]+.5,ang[0]+15,sum(ang)/2,ang[1]-15,ang[1]-.5,ang[1]+.5):
   for h in (z[0]-.2,z[0]+.2,sum(z)/2,z[1]-.2,z[1]+.2):
    present=ang[0]<t<ang[1] and z[0]<h<z[1]
    assert inside(cl[owner],polar(C,r-.1,t,h)) and not inside(cl[owner],polar(C,r+.1,t,h))
    for rad in (r-.1,r+.1,ro-.1,ro+.1):
     assert inside(cl[wrap],polar(C,rad,t,h))==(present and r<rad<ro),('bond angular/height ownership',id,t,h,rad);probes+=1
  rows.append({'id':id,'owners':[owner,wrap],'center_xy_mm':C,'radius_mm':r,'angle_deg':ang,'z_mm':z,'actual_common_face_area_mm2':common.Area(),'analytic_face_area_mm2':exp,'actual_opposing_normals':[list(fn.toTuple()),list(gn.toTuple())],'local_owner_probes':probes,'closed_line':False,'physical_layer':False})
 assert d['P2_WRAP'].intersect(d['P4_SECTOR']).Area()<1e-6
 cuts=[]
 for coord,owners in [(35,{'P1_BASE','P2_WRAP'}),(100,{'P1_BASE','P3_SUPPORT','P4_SECTOR'})]:
  g,sec=full_cut(d,coord);assert set(sec)==owners,('true radial section members',coord,sec.keys())
  cuts.append({'coordinate_mm':coord,'actual_section_occurrences':sorted(sec),'remaining_halfspace_mm3':{n:v['remaining_volume_mm3'] for n,v in sec.items()}})
 return a,d,{'step_sha256':sha(path),'occurrences':records,'quantities':{1:1,2:1,3:1,4:1},'xcaf_unique_definitions':4,'xcaf_named_occurrences':4,'pairwise_nonoverlap_count':6,'actual_contact_regions':rows,'actual_radial_cuts':cuts,'xcaf_inventory':inv,'manufacturing_release_allowed':False}
