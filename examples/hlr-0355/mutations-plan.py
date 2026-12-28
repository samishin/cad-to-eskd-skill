"""Unexecuted CAD mutation input plan, pure structured clone generator."""
import json,copy
from pathlib import Path
RAW=json.loads(Path(__file__).with_name('requirements-plan.json').read_text())
def variants():
 def edit(name,fn,expected):
  p=copy.deepcopy(RAW);fn(p);return {'name':name,'source':p,'expected':expected}
 def setpath(p,path,v):
  for n in path[:-1]:p=p[n]
  p[path[-1]]=v
 def q(name,path,v,expected):return edit(name,lambda p:setpath(p,path,v),expected)
 return [q('wall_wrong_angle',('shell','face_draft_deg'),0,'actual planar inclinations & section levels'),q('wall_horizontal_not_normal',('shell','wall_normal_thickness'),2.998172,'independent normal-thickness planes'),q('floor_changed',('shell','floor_thickness'),3.5,'actual floor/roof relationship'),q('boss_A_shift_equal_volume',('bosses',0,'center_xy'),[-27,-15],'actual addressed center A'),q('boss_B_shift_equal_volume',('bosses',1,'center_xy'),[25,20],'actual addressed center B'),q('boss_A_wrong_taper',('bosses',0,'top_radius'),8.5,'true cone and local seat radius'),q('A_bore_through',('bosses',0,'blind_bore_floor_z'),-1,'material and void probes below bore floor'),q('B_bore_floor_wrong',('bosses',1,'blind_bore_floor_z'),8,'distinct blind floor'),q('R1_equal_volume_shift',('ribs',0,'fixed_other_axis_center'),-5,'rib center station & material void'),q('R2_wrong_height',('ribs',1,'wall_top_z'),14,'distinct section height'),q('R3_wrong_thickness',('ribs',2,'thickness'),2.5,'actual normal rib gap & width'),q('Ra_wrong_face',('explicit_educational_requirements',1,'geometry_address'),'BB top annular face z15','authority address S1'),q('Ra_as_molded',('explicit_educational_requirements',1,'material_removal_required'),False,'removal requirement'),q('H7_without_justification',('general_tolerance',),{'field':'H7','source':'automatic','justification':None},'block unsupported authority; H7 absent table2 then §2 exception only by justification'),q('general_m_unjustified',('general_tolerance',),{'standard':'30893.1-2002','class':'m','source':'automatic'},'block conditional scope'),q('invented_density',('material_authority','density'),1.2,'unconfirmed material/density cannot set mass'),q('auto_shrinkage',('material_authority','shrinkage'),.02,'geometry cannot assign shrinkage'),q('fake_measurement',('measurement_context','actual_measurement_done'),True,'no test receipt; not as-built measurement')]
if __name__=='__main__':
 x=variants();assert len(x)==18 and len({v['name'] for v in x})==18;print(json.dumps([{'name':v['name'],'expected':v['expected']} for v in x],ensure_ascii=False,indent=2))
