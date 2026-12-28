"""Pure structured mutation plan. Not actual CAD/PDF false accept evidence."""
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
 def swap(r):r['ribs'][0]['width_at_min'],r['ribs'][0]['width_at_max']=r['ribs'][0]['width_at_max'],r['ribs'][0]['width_at_min']
 def flatten(r):r['ribs'][0]['width_at_min']=4;r['ribs'][0]['width_at_max']=4
 def swap2(r):r['ribs'][1]['width_at_min'],r['ribs'][1]['width_at_max']=r['ribs'][1]['width_at_max'],r['ribs'][1]['width_at_min']
 def flatten2(r):r['ribs'][1]['width_at_min']=7;r['ribs'][1]['width_at_max']=7
 def shift_rect(r):r['windows']['rectangle']['x_min']+=2;r['windows']['rectangle']['x_max']+=2
 def rotate_rect(r):r['windows']['rectangle'].update(x_min=81,x_max=107,y_min=22,y_max=58)
 return [edit('R1_equal_volume_reverse_taper',swap,'actual station thickness and tapered side planes'),edit('R1_same_volume_uniform',flatten,'nonuniform transverse width'),edit('R2_equal_volume_reverse_taper',swap2,'different taper direction'),edit('R2_same_volume_uniform',flatten2,'nonuniform transverse width'),setp('R1_equal_volume_shift',('ribs',0,'center_y'),13.5,'same volume, different station'),setp('R2_equal_volume_shift',('ribs',1,'center_y'),65,'address'),setp('R1_wrong_height',('ribs',0,'z_max'),18,'full and transverse cut height'),setp('R2_wrong_height',('ribs',1,'z_max'),18,'different height'),setp('W1_equal_volume_shift',('windows','round','center_xy'),[40,40],'actual circular face center'),edit('W2_equal_volume_shift',shift_rect,'rectangular actual wall address'),edit('W2_equal_volume_rotate',rotate_rect,'rectangular x/y extents'),setp('W1_blind',('windows','round','z_range'),[2,8],'bottom material/void'),setp('W2_blind',('windows','rectangle','z_range'),[0,6],'top material/void'),setp('hole_same_volume_shift',('mounting_holes','centers_xy',0),[8,10],'mounting address'),setp('wrong_longitudinal_section_role',('section_plan',2,'role'),'full_cut_transverse_hatchet','longitudinal cut actual rib, §9.6 no hatch'),setp('wrong_transverse_section_role',('section_plan',0,'role'),'full_cut_longitudinal_unhatched','transverse rib must hatch'),setp('invented_material',('material',),'неподтвержденная марка','missing independent authority'),setp('invented_general_tolerance',('general_tolerance',),'mK','missing independent authority')]
if __name__=='__main__':
 x=variants();assert len(x)==18 and len({r['id'] for r in x})==18;print(json.dumps([{'id':r['id'],'expected':r['expected']} for r in x],ensure_ascii=False,indent=2))
