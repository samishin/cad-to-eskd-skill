"""Pure structured mutation input plan, no actual CAD reject evidence."""
import json,copy
from pathlib import Path
Q=json.loads(Path(__file__).with_name('requirements.json').read_text())
def variants():
 def edit(n,fn,reason):
  r=copy.deepcopy(Q);fn(r);return {'id':n,'requirements':r,'expected':reason}
 def setp(n,path,v,reason):
  def fn(r):
   for k in path[:-1]:r=r[k]
   r[path[-1]]=v
  return edit(n,fn,reason)
 def swap_radius(r):a=r['closed_contours'][1];a['left_radius'],a['right_radius']=a['right_radius'],a['left_radius']
 def shift(r,idx,dx,dy):
  a=r['closed_contours'][idx]
  for key in ('left_center_xy','right_center_xy'):a[key][0]+=dx;a[key][1]+=dy
 def both(r):shift(r,0,1.5,0);shift(r,1,1.5,0)
 def open_radius(r):r['edge_open_contour'].update(radius=1.4,corridor_width=2.8)
 return [edit('S2_equal_volume_reverse_ends_same_web',swap_radius,'same volume and minimum nominal value, but actual x-address shifts 70→35 and radii swapped'),edit('S1_equal_volume_shift',lambda r:shift(r,0,-1,0),'actual arc centers and tangent end positions'),edit('S2_equal_volume_y_shift',lambda r:shift(r,1,0,.4),'true minimum web becomes 2.3'),edit('both_equal_volume_same_web_shift',both,'same web value, different x-address'),edit('S2_merge_with_S1',lambda r:shift(r,1,0,-2.1),'loss of two independent closed voids'),setp('S1_wrong_R',('closed_contours',0,'left_radius'),1.2,'actual radius'),setp('S2_wrong_small_R',('closed_contours',1,'left_radius'),1.5,'actual small-radius arc'),setp('S2_wrong_large_R',('closed_contours',1,'right_radius'),1.8,'actual large-radius arc and web'),setp('S1_blind',('closed_contours',0,'z_range'),[2,10],'bottom topology and material/void'),setp('S2_blind',('closed_contours',1,'z_range'),[0,8],'top topology'),setp('S3_closed_bridge',('edge_open_contour','mouth_y'),68.5,'outer wire no notch, top bridge falsely closes opening'),setp('S3_shift_equal_volume',('edge_open_contour','center_xy'),[101,51],'edge mouth/terminal address'),edit('S3_wrong_radius',open_radius,'actual terminal arc and tangent corridor'),setp('S3_blind',('edge_open_contour','z_range'),[0,8],'open notch must extend through both faces'),setp('wrong_nominal_web_address',('nominal_web','address_x_mm'),35,'actual independent closest point x70'),setp('invented_min_requirement',('nominal_web','manufacturing_minimum_requirement'),1.9,'nominal derived dimension not functional minimum without explicit authority'),setp('invented_edm_process',('process_authority','assigned_process'),'проволочная электроэрозия','no process authority'),setp('invented_wire_diameter',('process_authority','wire_diameter'),.25,'geometry cannot assign technology'),setp('invented_material',('material',),'неподтвержденная марка','material authority missing')]
if __name__=='__main__':
 x=variants();assert len(x)==19 and len({r['id'] for r in x})==19;print(json.dumps([{'id':r['id'],'expected':r['expected']} for r in x],ensure_ascii=False,indent=2))
