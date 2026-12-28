"""Structured plan: mutations not CAD executed; equal-volume/state/address risks."""
from pathlib import Path
import json,copy
Q=json.loads(Path(__file__).with_name('requirements.json').read_text())
def variants():
 def edit(n,fn,reason):
  r=copy.deepcopy(Q);fn(r);return {'id':n,'requirements':r,'expected':reason}
 def setp(n,path,v,reason):
  def fn(r):
   for k in path[:-1]:r=r[k]
   r[path[-1]]=v
  return edit(n,fn,reason)
 def shift(r):r['keyhole']['center_xy'][0]+=2;r['keyhole']['corridor_terminal_center_xy'][0]+=2
 def both_boms(r):r['parts'][0]['quantity']=2;r['parts'][1]['quantity']=2
 def swap(r):r['parts'][0]['occurrences'],r['parts'][1]['occurrences']=r['parts'][1]['occurrences'],r['parts'][0]['occurrences']
 return [edit('keyhole_same_volume_shift',shift,'closed wire true address'),setp('keyhole_blind',('keyhole','z_range'),[2,8],'through top/bottom topology'),setp('edge_slot_closed',('edge_slot','mouth_y'),1.5,'slot must open externally'),setp('edge_slot_same_area_shift',('edge_slot','center_xy'),[88,16],'actual edge slot address'),setp('receiver_B_wrong_angle',('insert_seat','receivers',1,'radial_angle_deg'),180,'receiver location and overlap actual B'),setp('receiver_shallow',('insert_seat','floor_z'),3,'nominal contact and insertion depth'),setp('eccentric_bore_shift_equal_volume',('insert','bore_center_local'),[-2.5,1],'same volume, wrong bore phases in both states'),setp('outer_radius_wrong',('insert','local_outer_radius'),10.3,'actual pocket interference'),setp('tongue_missing',('insert','single_integral_tongue','x_max_local'),9.7,'actual key geometry'),setp('state_B_same_as_A',('configurations',1,'angle_deg'),0,'actual matrix and eccentric bore position must differ'),setp('state_B_wrong_45',('configurations',1,'angle_deg'),45,'interference + unapproved angle'),setp('state_B_wrong_180',('configurations',1,'angle_deg'),180,'interference + unapproved angle'),setp('state_B_z_shift',('configurations',1,'locations','P2_ECC_INSERT',2,3),2.2,'actual contact gap'),setp('state_A_z_overlap',('configurations',0,'locations','P2_ECC_INSERT',2,3),1.8,'actual volumetric overlap'),edit('occurrence_names_swap',swap,'definition identity and semantic positions not quantity only'),edit('summed_alternate_bom',both_boms,'A/B each one plate/insert, not four components'),setp('invented_moving_claim',('configuration_policy','continuous_rotation_allowed'),True,'not established; actual overlap at45'),setp('invented_removability',('configuration_policy','removability_proven'),True,'no assembly sequence authority'),setp('invented_fit',('assembly_contact_authority','fit_class'),'H7/h6','geometry does not assign fit'),setp('invented_load',('configuration_policy','load_capacity_proven'),True,'no design/measurement authority')]
if __name__=='__main__':
 x=variants();assert len(x)==20 and len({r['id'] for r in x})==20;print(json.dumps([{'id':r['id'],'expected':r['expected']} for r in x],ensure_ascii=False,indent=2))
