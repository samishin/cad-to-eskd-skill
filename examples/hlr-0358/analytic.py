"""Pure source arithmetic; not tested CAD/PDF, no real vehicle/component qualification."""
import math,json,copy,hashlib
from pathlib import Path
p=Path(__file__).parent
r=json.loads((p/'requirements.json').read_text())
def req(ok,code):
 if not ok:raise ValueError(code)
def volume_box(b):return math.prod(hi-lo for lo,hi in b)
def inside(box,q):return all(lo<c<hi for (lo,hi),c in zip(box,q))
def angle(c):return math.radians(c['angular_interval_deg'][1]-c['angular_interval_deg'][0])
def area(c):
 if c['cross_section']=='rectangular':return c['width']*(c['top_z']-c['floor_z'])
 return c['width']*(c['top_z']-c['semicircle_center_z'])+math.pi*c['semicircle_radius']**2/2
def volume(g):
 A=g['channel_A'];B=g['channel_B'];T=g['rigid_tongue'];M=g['mounting_pad']
 tv=(T['x'][1]-T['x'][0])*(T['y'][1]-T['y'][0])*((T['top_z_at_tip']+T['top_z_at_root'])/2-T['bottom_z'])
 return volume_box(g['body_xyz'])-sum(angle(c)*c['path_radius']*area(c) for c in (A,B))+tv+volume_box(M['xyz'])
def channel_void(xyz,c):
 x,y,z=xyz;cx,cy=c['center_xy'];theta=math.degrees(math.atan2(y-cy,x-cx))%360;u=math.hypot(x-cx,y-cy)-c['path_radius']
 if not c['angular_interval_deg'][0]<theta<c['angular_interval_deg'][1] or not abs(u)<c['width']/2:return False
 if c['cross_section']=='rectangular':return c['floor_z']<z<c['top_z']
 zc=c['semicircle_center_z'];R=c['semicircle_radius']
 return zc<=z<c['top_z'] or (z<zc and u*u+(z-zc)**2<R*R)
def solid(g,q):
 x,y,z=q; T=g['rigid_tongue'];t=(y-T['y'][0])/(T['y'][1]-T['y'][0]);top=T['top_z_at_tip']+t*(T['top_z_at_root']-T['top_z_at_tip'])
 body=inside(g['body_xyz'],q) and not any(channel_void(q,g[k]) for k in ('channel_A','channel_B'))
 tongue=T['x'][0]<x<T['x'][1] and T['y'][0]<y<T['y'][1] and T['bottom_z']<z<top
 return body or tongue or inside(g['mounting_pad']['xyz'],q)
def witness(q):
 req(q['designation']=='СПУРВ.0358' and q['revision']=='01' and q['manufacturing_release_allowed'] is False,'identity/release')
 req(q['model_stage']=='finished_educational','stage')
 g=q['geometry']
 for k in r['geometry']:req(g[k]==r['geometry'][k],k+' geometry/address')
 req(q['surface_authority']==r['surface_authority'],'surface/address')
 req(q['dimension_authority']==r['dimension_authority'],'nominal/tolerance authority')
 req(q['section_plan']==r['section_plan'],'section address')
 req(q['other_requirements']==r['other_requirements'],'unknown invention')
 A=g['channel_A'];B=g['channel_B']
 req(math.dist(A['center_xy'],B['center_xy'])>A['path_radius']+A['width']/2+B['path_radius']+B['width']/2,'channels disjoint by conservative envelope')
 req(B['width']==2*B['semicircle_radius'] and B['floor_z']==B['semicircle_center_z']-B['semicircle_radius'],'semicircular bottom tangent')
 probes=[]
 def test(xyz,v):
  req(solid(g,xyz)==v,'material probe '+str(xyz));probes.append([xyz,v])
 def polar(c,phi,u,z):
  cx,cy=c['center_xy'];theta=math.radians(phi);rad=c['path_radius']+u
  return (cx+rad*math.cos(theta), cy+rad*math.sin(theta),z)
 for phi in (.1,20,45,65,89.9):
  for u in (-4.1,-3.9,0,3.9,4.1):
   for z in (15.9,16.1,25.9):test(polar(A,phi,u,z),not(abs(u)<4 and z>16))
 for phi in (180.1,200,225,250,269.9):
  for u in (-5.1,-4,-2,0,2,4,5.1):
   for z in (12.9,13.1,15,17.9,18.1,25.9):
    test(polar(B,phi,u,z),not(abs(u)<5 and (z>=18 or u*u+(z-18)**2<25)))
 for y in (-15.9,-8,-.1):
  top=12+(y+16)*.5
  for x in (53.9,54.1,62,69.9,70.1):
   for z in (5.9,6.1,top-.1,top+.1):test((x,y,z),54<x<70 and 6<z<top)
 for x,y,v in [(47.1,42,True),(46.9,42,False),(81.9,42,True),(82.1,42,False),(62,30.1,True),(62,29.9,False),(62,53.9,True),(62,54.1,False)]:test((x,y,-3),v)
 # Four open-end witness near boundary and retained surrounding wall. 
 for xyz,v in [((26,.01,20),False),((.01,26,20),False),((94,87.99,20),False),((125.99,56,20),False),((18,.01,20),True),((.01,18,20),True),((85,87.99,20),True),((125.99,47,20),True)]:test(xyz,v)
 # Independent segment check: A y=x through x0..88, B y=x-38 through x38..126.
 # Projection of the opposite corner onto either line is beyond the finite in-body segment.
 def point_segment_distance(pt,a,b):
  v=(b[0]-a[0],b[1]-a[1]);t=max(0,min(1,sum((pt[i]-a[i])*v[i] for i in (0,1))/sum(j*j for j in v)))
  return math.dist(pt,tuple(a[i]+t*v[i] for i in (0,1)))
 dA=point_segment_distance(B['center_xy'],(0,0),(88,88));dB=point_segment_distance(A['center_xy'],(126,88),(38,0))
 req(dA==38 and dA>37 and dB==38 and dB>30,'finite section excludes opposite channel')
 # Both oblique removed sections also intersect the pad; preserve this material, not omit it.
 areas={'A-A':88*math.sqrt(2)*26-area(A)+7*math.sqrt(2)*4,'B-B':88*math.sqrt(2)*26-area(B)+14*math.sqrt(2)*4,'V-V':88*26+160+96}
 return {'scope':'source-only arithmetic','volume_mm3':volume(g),'probes':len(probes),'material_probe_rows':probes,'normal_channel_areas_mm2':{'A':area(A),'B':area(B)},'channel_swept_volumes_mm3':{'A':angle(A)*A['path_radius']*area(A),'B':angle(B)*B['path_radius']*area(B)},'paths_disjoint_envelope_gap_mm':math.dist(A['center_xy'],B['center_xy'])-30-37,'section_min_distance_to_other_channel_center_mm':{'A-A':dA,'B-B':dB},'section_material_areas_mm2':areas,'tongue_center_section_area_mm2':160,'pad_center_section_area_mm2':96}

out=witness(r);tests=[]
def neg(name,fn,equal_volume=False):
 q=copy.deepcopy(r);fn(q)
 if equal_volume:req(abs(volume(q['geometry'])-out['volume_mm3'])<1e-8,name+' not equal volume')
 try:witness(q)
 except ValueError as e:tests.append([name,str(e),equal_volume]);return
 raise AssertionError(name)
neg('A_shift_axis',lambda q:q['geometry']['channel_A'].__setitem__('center_xy',[2,0]),True)
neg('B_shift_axis',lambda q:q['geometry']['channel_B'].__setitem__('center_xy',[126,86]),True)
neg('B_shift_arc',lambda q:q['geometry']['channel_B'].__setitem__('angular_interval_deg',[190,280]),True)
neg('A_closed_end',lambda q:q['geometry']['channel_A'].__setitem__('open_faces',['X0','Z26']),True)
neg('B_flat_floor',lambda q:q['geometry']['channel_B'].__setitem__('cross_section','rectangular'))
neg('B_wrong_depth',lambda q:q['geometry']['channel_B'].__setitem__('semicircle_center_z',17))
neg('wrong_B_width',lambda q:q['geometry']['channel_B'].__setitem__('width',8))
neg('tongue_shift',lambda q:q['geometry']['rigid_tongue'].__setitem__('x',[55,71]),True)
neg('tongue_reversed_slope',lambda q:q['geometry']['rigid_tongue'].update({'top_z_at_tip':20,'top_z_at_root':12}),True)
neg('pad_shift',lambda q:q['geometry']['mounting_pad']['xyz'].__setitem__(0,[48,83]),True)
neg('false_connectivity',lambda q:q['geometry']['relations'].__setitem__('channels_interior_disjoint',False),True)
neg('Ra_wrong_face',lambda q:q['surface_authority']['A.floor'].__setitem__('plane_z',13),True)
neg('Ra_swap',lambda q:q['surface_authority']['B.round_floor'].__setitem__('Ra_max_um',3.2),True)
neg('invent_clip_force',lambda q:q['other_requirements'].__setitem__('elastic_force',20),True)
neg('invent_mold_shrinkage',lambda q:q['other_requirements'].__setitem__('shrinkage',.02),True)
neg('wrong_section',lambda q:q['section_plan'][0].__setitem__('azimuth_deg',0),True)
neg('wrong_revision',lambda q:q.__setitem__('revision','02'),True)
neg('release_true',lambda q:q.__setitem__('manufacturing_release_allowed',True),True)
out['targeted_negatives']=tests;out['raw_sha256']=hashlib.sha256((p/'requirements.json').read_bytes()).hexdigest()
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
