"""Analytic source-only witness; no actual geometry kernel or drawing."""
import copy,json,math,hashlib
from pathlib import Path
p=Path(__file__).parent
r=json.loads((p/'requirements.json').read_text())
def req(ok,code):
 if not ok:raise ValueError(code)
def sector_area(a):
 return math.pi*(a['radii'][1]**2-a['radii'][0]**2)*(a['angles_deg'][1]-a['angles_deg'][0])/360
def roundrect_area(b):
 return math.prod(hi-lo for lo,hi in b['xy'])-(4-math.pi)*b['rounded_corner_R']**2
def cap(R,a):return R*R*math.acos(a/R)-a*math.sqrt(R*R-a*a)
def volume(g):
 body=g['body'];A=g['front_land_A'];B=g['rear_land_B'];F1=g['flat_F1'];F2=g['flat_F2']
 return (math.pi*(body['outer_radius']**2-g['bore']['radius']**2)-cap(body['outer_radius'],abs(F1['coordinate'])))*(body['z'][1]-body['z'][0])-cap(body['outer_radius'],abs(F2['coordinate']))*(F2['z'][1]-F2['z'][0])+sector_area(A)*(A['z'][1]-A['z'][0])+roundrect_area(B)*(B['z'][1]-B['z'][0])
def mat(g,xyz):
 x,y,z=xyz; A=g['front_land_A'];B=g['rear_land_B']; F1=g['flat_F1'];F2=g['flat_F2']
 body=0<z<18 and math.hypot(x,y)<g['body']['outer_radius'] and math.dist((x,y),g['bore']['center_xy'])>g['bore']['radius']
 body=body and x>F1['coordinate'] and not (F2['z'][0]<z<F2['z'][1] and y>F2['coordinate'])
 rho=math.dist((x,y),A['center_xy']); theta=math.degrees(math.atan2(y-A['center_xy'][1],x-A['center_xy'][0]))
 front=A['z'][0]<z<A['z'][1] and A['radii'][0]<rho<A['radii'][1] and A['angles_deg'][0]<theta<A['angles_deg'][1]
 (x0,x1),(y0,y1)=B['xy'];R=B['rounded_corner_R']
 c=(min(max(x,x0+R),x1-R),min(max(y,y0+R),y1-R))
 rear=B['z'][0]<z<B['z'][1] and math.dist((x,y),c)<R
 return body or front or rear
def witness(q):
 req(q['designation']=='СПУРВ.0341' and q['revision']=='01' and q['manufacturing_release_allowed'] is False,'identity/release')
 req(q['model_stage']=='finished_educational','stage')
 req(q['axes']==r['axes'],'axis authority')
 g=q['geometry']
 for k in r['geometry']:req(g[k]==r['geometry'][k],k+' geometry/address')
 req(q['surface_authority']==r['surface_authority'],'surface state/method/address')
 req(q['dimension_authority']==r['dimension_authority'],'nominal or tolerance authority')
 req(q['section_plan']==r['section_plan'],'section address')
 req(q['other_requirements']==r['other_requirements'],'unknown invention')
 A=g['front_land_A'];B=g['rear_land_B']; probes=[]
 def test(xyz,v):
  req(mat(g,xyz)==v,'material probe '+str(xyz));probes.append([xyz,v])
 for z in (1,9.5,17.9):
  for deg in (0,90,180,270):
   t=math.radians(deg)
   for rad,v in [(17.9,False),(18.1,True)]:
    test((8+rad*math.cos(t),-5+rad*math.sin(t),z),v)
 for deg in (-31,-29,0,45,89,91):
  t=math.radians(deg)
  for rad in (23.9,24.1,28,31.9,32.1):
   test((8+rad*math.cos(t),-5+rad*math.sin(t),19),-30<deg<90 and 24<rad<32)
 for z in (1,8.9,9.1,17.9):
  for x,v in [(-39.1,False),(-38.9,True)]:test((x,0,z),v)
  for y in (39.9,40.1):test((0,y,z),y<40 or z>9)
 for x,y,v in [(-26.9,23,True),(-27.1,23,False),(-17.5,15.1,True),(-17.5,14.9,False),(-26.9,15.1,False),(-24,18,True),(-8.1,23,True),(-7.9,23,False),(-17.5,30.9,True),(-17.5,31.1,False)]:
  test((x,y,-1),v)
 # Independent conservative pad envelope: neither bore/outer flats nor local relief intersects footprint.
 req(math.hypot(8,-5)+32<46 and 8-32>-39,'front land supported')
 req(max(math.hypot(x,y) for x in (-27,-8) for y in (15,31))<46 and math.hypot(-8-8,15+5)>18 and -27>-39 and 31<40,'rear land supported')
 req(math.hypot(39,40)>46,'flat caps disjoint')
 return {'scope':'source-only arithmetic','volume_mm3':volume(g),'probes':len(probes),'material_probe_rows':probes,'A_area_mm2':sector_area(A),'B_area_mm2':roundrect_area(B),'F1_chord_mm':2*math.sqrt(46**2-39**2),'F2_chord_mm':2*math.sqrt(46**2-40**2),'flat_F1_axial_length':18,'flat_F2_axial_length':9,'axis_offset_mm':math.hypot(8,5)}
out=witness(r);tests=[]
def neg(name,fn,equal_volume=False):
 q=copy.deepcopy(r);fn(q)
 if equal_volume:req(abs(volume(q['geometry'])-out['volume_mm3'])<1e-8,name+' not equal volume')
 try:witness(q)
 except ValueError as e:tests.append([name,str(e),equal_volume]);return
 raise AssertionError(name)
neg('bore_axis_shift',lambda q:q['geometry']['bore'].__setitem__('center_xy',[7,-5]),True)
neg('sector_phase_shift',lambda q:q['geometry']['front_land_A'].__setitem__('angles_deg',[-20,100]),True)
neg('rear_land_shift',lambda q:q['geometry']['rear_land_B'].__setitem__('xy',[[-26,-7],[15,31]]),True)
neg('sector_wrong_outer_axis',lambda q:q['geometry']['front_land_A'].__setitem__('center_xy',[0,0]),True)
neg('flat_F2_wrong_axial_half',lambda q:q['geometry']['flat_F2'].__setitem__('z',[9,18]),True)
neg('flat_F2_full_height',lambda q:q['geometry']['flat_F2'].__setitem__('z',[0,18]))
neg('flat_F1_wrong_depth',lambda q:q['geometry']['flat_F1'].__setitem__('coordinate',-38))
neg('rear_corner_wrong_radius',lambda q:q['geometry']['rear_land_B'].__setitem__('rounded_corner_R',2))
neg('front_wrong_height',lambda q:q['geometry']['front_land_A'].__setitem__('z',[18,21]))
neg('Ra_swapped',lambda q:q['surface_authority']['A.top'].__setitem__('Ra_max_um',3.2),True)
neg('grind_omitted',lambda q:q['surface_authority']['A.top'].__setitem__('method',None),True)
neg('grind_wrong_face',lambda q:q['surface_authority']['B.bottom'].__setitem__('method','Шлифовать'),True)
neg('Ra_wrong_face',lambda q:q['surface_authority']['A.top'].__setitem__('plane_z',18),True)
neg('Ra_implies_removal',lambda q:q['surface_authority']['B.bottom'].__setitem__('material_removal',True),True)
neg('general_Ra_invented',lambda q:q['other_requirements'].__setitem__('other_roughness',3.2),True)
neg('grinding_stock_invented',lambda q:q['other_requirements'].__setitem__('grinding_stock',.2),True)
neg('section_shift',lambda q:q['section_plan'][0].__setitem__('coordinate',0),True)
neg('wrong_revision',lambda q:q.__setitem__('revision','02'),True)
neg('release_true',lambda q:q.__setitem__('manufacturing_release_allowed',True),True)
out['targeted_negatives']=tests;out['raw_sha256']=hashlib.sha256((p/'requirements.json').read_bytes()).hexdigest()
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
