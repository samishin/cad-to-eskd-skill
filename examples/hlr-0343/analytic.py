"""Pure source arithmetic, no actual CAD or PDF."""
import math,json,copy,hashlib
from pathlib import Path
p=Path(__file__).parent
r=json.loads((p/'requirements.json').read_text())
def req(ok,code):
 if not ok:raise ValueError(code)
def vol(b):return math.prod(max(0,hi-lo) for lo,hi in b)
def common(a,b):return [[max(lo,lo2),min(hi,hi2)] for (lo,hi),(lo2,hi2) in zip(a,b)]
def volume(g):
 n=g['groove_A']['narrow_xyz'];w=g['groove_A']['wide_xyz'];b=g['groove_B']['box_xyz'];u=g['underside_relief']['box_xyz']
 return vol(g['outer_box_xyz'])-vol(n)-vol(w)-vol(b)-vol(u)+vol(common(n,b))+vol(common(w,b))
def inside(box,q):return all(lo<c<hi for (lo,hi),c in zip(box,q))
def solid(g,q):
 return inside(g['outer_box_xyz'],q) and not any(inside(b,q) for b in [g['groove_A']['narrow_xyz'],g['groove_A']['wide_xyz'],g['groove_B']['box_xyz'],g['underside_relief']['box_xyz']])
def witness(q):
 req(q['designation']=='СПУРВ.0343' and q['revision']=='01' and q['manufacturing_release_allowed'] is False,'identity/release')
 req(q['model_stage']=='finished_educational','stage')
 g=q['geometry']
 for k in r['geometry']:req(g[k]==r['geometry'][k],k+' geometry/address')
 req(q['surface_authority']==r['surface_authority'],'surface/address')
 req(q['dimension_authority']==r['dimension_authority'],'nominal/tolerance authority')
 req(q['section_plan']==r['section_plan'],'section address')
 req(q['other_requirements']==r['other_requirements'],'unknown invention')
 n=g['groove_A']['narrow_xyz'];w=g['groove_A']['wide_xyz'];b=g['groove_B']['box_xyz'];u=g['underside_relief']['box_xyz']
 req(vol(common(n,b))==0 and vol(common(w,b))==6144,'actual overlap')
 req(all(vol(common(v,u))==0 for v in (n,w,b)),'internal underside disjoint')
 # N/W share exact positive area end face. Connectivity of removed volumes across relative interior.
 req(n[0][1]==w[0][0] and min(n[1][1],w[1][1])-max(n[1][0],w[1][0])==12 and n[2]==w[2],'A step communication')
 probes=[]
 def test(xyz,v):
  req(solid(g,xyz)==v,'material probe '+str(xyz));probes.append([xyz,v])
 for x,width in ((.1,12),(28,12),(53.9,12),(54.1,24),(68,24),(100,24),(131.9,24)):
  for z in (24.1,39.9):
   for y,v in ((21.9,True),(22.1,False),(22+width-.1,False),(22+width+.1,True)):
    test((x,y,z),v)
  for y in (23,30):test((x,y,23.9),True)
 for y in (.1,12,22.1,33,45.9,46.1,60,83.9):
  for z,v in ((13.9,True),(14.1,False),(23.9,False),(39.9,False)):test((84,y,z),v)
 for x in (28,84,108):
  for y,z,v in ((57.9,3,True),(58.1,3,False),(70,5.9,False),(70,6.1,True),(70,13.9,True)):
   test((x,y,z),v)
 # Open-to-edge probes just inside each of four mouths and adjacent retained material.
 for xyz,v in [((.01,28,30),False),((131.99,40,30),False),((84,.01,20),False),((84,83.99,20),False),((75.9,12,20),True),((92.1,12,20),True)]:test(xyz,v)
 # True transverse section areas from rectangle decomposition, not source-reported areas.
 secA=84*40-26*6-12*16;secB=84*40-26*6-24*16;secV=132*24-16*10;secG=84*14-26*6
 return {'scope':'source-only arithmetic','volume_mm3':volume(g),'probes':len(probes),'material_probe_rows':probes,'groove_overlap_mm3':vol(common(w,b)),'A_step_contact_area_mm2':12*16,'minimum_web_mm':14-6,'void_groups_interior':[['A.narrow','A.wide','B'],['underside_relief']],'expected_section_material_areas_mm2':{'A-A':secA,'B-B':secB,'V-V':secV,'G-G':secG}}
out=witness(r);tests=[]
def neg(name,fn,equal_volume=False):
 q=copy.deepcopy(r);fn(q)
 if equal_volume:req(abs(volume(q['geometry'])-out['volume_mm3'])<1e-8,name+' not equal volume')
 try:witness(q)
 except ValueError as e:tests.append([name,str(e),equal_volume]);return
 raise AssertionError(name)
neg('B_shift_ten_keeps_overlap',lambda q:q['geometry']['groove_B']['box_xyz'].__setitem__(0,[86,102]),True)
neg('A_width_step_wrong_side',lambda q:q['geometry']['groove_A']['wide_xyz'].__setitem__(1,[10,34]),True)
neg('A_both_sections_shift_Y',lambda q:[q['geometry']['groove_A'][k].__setitem__(1,[lo+6,hi+6]) for k,(lo,hi) in [('narrow_xyz',(22,34)),('wide_xyz',(22,46))]],True)
neg('underside_relief_wrong_side',lambda q:q['geometry']['underside_relief']['box_xyz'].__setitem__(1,[0,26]),True)
neg('A_step_position_wrong',lambda q:q['geometry']['groove_A']['narrow_xyz'].__setitem__(0,[0,55]))
neg('B_shallower',lambda q:q['geometry']['groove_B']['box_xyz'].__setitem__(2,[24,40]))
neg('B_blind_rear',lambda q:q['geometry']['groove_B']['box_xyz'].__setitem__(1,[0,80]))
neg('A_closed_left',lambda q:q['geometry']['groove_A']['narrow_xyz'].__setitem__(0,[2,54]))
neg('false_disconnected',lambda q:q['geometry']['void_relation'].__setitem__('interior_groove_union','disconnected'),True)
neg('false_merge_with_bottom',lambda q:q['geometry']['void_relation'].__setitem__('underside_relief_disjoint_from_top_grooves',False),True)
neg('invent_datum',lambda q:q['surface_authority']['REF_LOW'].__setitem__('role','datum A'),True)
neg('reference_Ra_swap',lambda q:q['surface_authority']['REF_LOW'].__setitem__('Ra_max_um',3.2),True)
neg('reference_wrong_plane',lambda q:q['surface_authority']['REF_HIGH'].__setitem__('plane_z',0),True)
neg('A_floor_wrong_address',lambda q:q['surface_authority']['A.wide_floor_right'].__setitem__('plane_z',14),True)
neg('invent_process',lambda q:q['other_requirements'].__setitem__('machining_process','milling'),True)
neg('section_wrong_station',lambda q:q['section_plan'][0].__setitem__('coordinate',84),True)
neg('wrong_width_tolerance',lambda q:q['dimension_authority']['deviations_pm_mm'].__setitem__('A_narrow_width',.1),True)
neg('wrong_revision',lambda q:q.__setitem__('revision','02'),True)
neg('release_true',lambda q:q.__setitem__('manufacturing_release_allowed',True),True)
out['targeted_negatives']=tests;out['raw_sha256']=hashlib.sha256((p/'requirements.json').read_bytes()).hexdigest()
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
