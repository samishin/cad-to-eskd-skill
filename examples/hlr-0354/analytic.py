"""Pure arithmetic source witness; no CAD, PDF, casting-process or release claim."""
import json, math, hashlib,copy
from pathlib import Path
p=Path(__file__).parent
r=json.loads((p/'requirements.json').read_text())
def req(ok,code):
 if not ok: raise ValueError(code)
def volume_box(b):return math.prod(hi-lo for lo,hi in b)
def inside(b,q):return all(lo<x<hi for (lo,hi),x in zip(b,q))
def volume(g):
 return volume_box(g['outer_box_xyz'])-volume_box(g['open_cavity_xyz'])+sum(volume_box(x['box_xyz']) for x in g['bosses'].values())+sum(volume_box(x['box_xyz'])-math.pi*(x['hole_d']/2)**2*(x['hole_z'][1]-x['hole_z'][0]) for x in g['feet'].values())
def solid(g,q):
 a=inside(g['outer_box_xyz'],q) and not inside(g['open_cavity_xyz'],q)
 a=a or any(inside(x['box_xyz'],q) for x in (*g['bosses'].values(),*g['feet'].values()))
 return a and not any(x['hole_z'][0]<q[2]<x['hole_z'][1] and math.dist(q[:2],x['hole_center_xy'])<x['hole_d']/2 for x in g['feet'].values())
def witness(q):
 req(q['designation']=='СПУРВ.0354' and q['revision']=='01' and q['manufacturing_release_allowed'] is False,'identity/release')
 req(q['model_stage']=='FINISHED_EDUCATIONAL_01','stage')
 g=q['geometry'];base=r['geometry']
 req(g['outer_box_xyz']==base['outer_box_xyz'] and g['open_cavity_xyz']==base['open_cavity_xyz'],'body/cavity_address')
 wi={}
 for k,b in base['bosses'].items():
  bb=g['bosses'][k]['box_xyz'];req(bb==b['box_xyz'],k+'_address')
  (x0,x1),(y0,y1),(z0,z1)=bb;y=(y0+y1)/2;z=(z0+z1)/2
  req(x1-x0==40,k+'_width')
  for yy in (y0+1,y,y1-1):
   for zz in (z0+1,z,z1-1):
    for xx,expected in [(x0-.1,False),(x0+.1,True),(x1-.1,True),(x1+.1,False)]:
     req(solid(g,(xx,yy,zz))==expected,k+'_directional_probe')
  wi[k]={'common_yz':[y,z],'opposing_planes_x':[x0,x1],'nominal_mm':40,'plane_area_each_mm2':(y1-y0)*(z1-z0),'probes':36}
 for k,b in base['feet'].items():
  f=g['feet'][k];req(f==b,k+'_address')
  x,y=f['hole_center_xy'];rad=f['hole_d']/2
  for z in (-5.9,-3,.1,4,7.9):
   for xx,v in ((x,False),(x+rad-.1,False),(x+rad+.1,True),(x-rad-.1,True)):
    req(solid(g,(xx,y,z))==v,k+'_blind_or_through')
  req(not solid(g,(x,y,8.1)),k+'_exit_cavity')
  wi[k]={'hole_probes':21,'bottom_net_area_mm2':(f['box_xyz'][0][1]-f['box_xyz'][0][0])*(f['box_xyz'][1][1]-f['box_xyz'][1][0])-math.pi*rad**2}
 for xyz,v in [((72,50,4),True),((72,50,9),False),((5,50,20),True),((139,50,20),True),((70,5,20),True),((70,95,20),True)]:
  req(solid(g,xyz)==v,'cavity/wall')
 req(q['surface_authority']==r['surface_authority'],'surface_authority_exact')
 req(q['casting_stage']==r['casting_stage'],'raw_stage_not_inferred')
 req(q['other_requirements']==r['other_requirements'],'unknowns_not_inferred')
 out={}
 for id_,d in q['dimension_authority'].items():
  req(d==r['dimension_authority'][id_],'dimension_authority_'+id_)
  states=[q['surface_authority'][x]['state'] for x in d['endpoints']]
  fields=[]
  for key,ref in [('machining_reference','M'),('casting_reference','C')]:
   if d[key] is not None:
    a=q['reference_authority'][ref]
    req(d[key]==ref and a==r['reference_authority'][ref] and id_ in a['applies_to'],'reference_'+ref)
    fields.append(([-300,300] if ref=='M' else [-550,550],ref))
  req(len(fields)==(2 if len(set(states))==2 else 1),'mixed_endpoints_both_references')
  field,ref=max(fields,key=lambda p:p[0][1]-p[0][0])
  out[id_]={'endpoint_states':states,'deviations_um':field,'width_um':field[1]-field[0],'limits_um':[40000+j for j in field],'selected_reference':ref}
 req(set(out)=={'D_P','D_Q','D_R'},'missing_address')
 req(q['section_plan']==r['section_plan'],'cut_addresses')
 return {'scope':'source-only arithmetic, not CAD/PDF verification', 'volume_mm3':volume(g),'probes':156,'witnesses':wi,'selected_local_widths':out,'raw_casting_stage':'BLOCKED_VR1_2_3_AND_ENTERPRISE_RULE_UNKNOWN'}
out=witness(r)
tests=[]
def neg(name,fn,equal_volume=False):
 q=copy.deepcopy(r);fn(q)
 if equal_volume:req(abs(volume(q['geometry'])-out['volume_mm3'])<1e-8,name+'_not_equal_volume')
 try:witness(q)
 except ValueError as e:tests.append({'name':name,'rejected':str(e),'equal_volume':equal_volume});return
 raise AssertionError(name)
neg('P_shift_6',lambda q:q['geometry']['bosses']['P']['box_xyz'].__setitem__(0,[21,61]),True)
neg('Q_shift_minus_6',lambda q:q['geometry']['bosses']['Q']['box_xyz'].__setitem__(0,[72,112]),True)
neg('R_shift_5',lambda q:q['geometry']['bosses']['R']['box_xyz'].__setitem__(0,[91,131]),True)
neg('F1_shift_hole',lambda q:q['geometry']['feet']['F1'].__setitem__('hole_center_xy',[23,24]),True)
neg('surface_swap_not_visible_in_step',lambda q:q['surface_authority']['R.minusX'].__setitem__('state','unmachined_cast'),True)
neg('R_swapped_endpoints',lambda q:q['dimension_authority']['D_R']['endpoints'].reverse(),True)
neg('missing_cast_reference',lambda q:q['dimension_authority']['D_R'].__setitem__('casting_reference',None),True)
neg('missing_machining_reference',lambda q:q['dimension_authority']['D_R'].__setitem__('machining_reference',None),True)
neg('wrong_nominal_bin',lambda q:q['dimension_authority']['D_Q'].__setitem__('nominal_mm',50),True)
neg('cast_as_whole_class',lambda q:q['reference_authority']['C'].__setitem__('class_role','whole_casting'),True)
neg('asymmetric_without_authority',lambda q:q['reference_authority']['C'].__setitem__('field','asymmetric'),True)
neg('reference_scope_wrong',lambda q:q['reference_authority']['M'].__setitem__('scope','casting'),True)
neg('invent_VR1',lambda q:q['casting_stage'].__setitem__('VR1_VR2_VR3_assignment','VR1'),True)
neg('invent_enterprise_rule',lambda q:q['casting_stage'].__setitem__('enterprise_rule_5_3','class 7'),True)
neg('wrong_stage',lambda q:q.__setitem__('model_stage','RAW'),True)
neg('wrong_section',lambda q:q['section_plan'][0].__setitem__('coordinate',23),True)
neg('hole_blind',lambda q:q['geometry']['feet']['F2']['hole_z'].__setitem__(1,7))
neg('invent_mass',lambda q:q['other_requirements'].__setitem__('mass',1200),True)
neg('release_true',lambda q:q.__setitem__('manufacturing_release_allowed',True),True)
neg('wrong_revision',lambda q:q.__setitem__('revision','02'),True)
out['targeted_negatives']=tests;out['raw_sha256']=hashlib.sha256((p/'requirements.json').read_bytes()).hexdigest()
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
