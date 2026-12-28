"""Derive independent selected gate assertions from stated standard clauses."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from hole_notation_edition_gate import eligibility,semantic_length
def main():
 tests=[]
 x={'edition':'2.318-81','date':'2026-12-28','nominal_diameter_mm':4,'scale':'1:2','no_axial_section':False,'ordinary_dimensions_impair_reading':False}
 def state(r,expected,label):
  a=eligibility(r);assert a['state']==expected and a['manufacturing_release_allowed'] is False,(label,a);tests.append({'case':label,'state':expected})
 state(x,'eligible_for_manual_notation_review','paper diameter 2 equals boundary')
 assert eligibility(x)['paper_diameter_mm']=='2'
 state({**x,'scale':'1:1'},'full_notation_required','nominal 4 at 1:1 not small')
 state({**x,'scale':'1:1','no_axial_section':True},'eligible_for_manual_notation_review','large diameter other basis')
 state({**x,'scale':'1:1','ordinary_dimensions_impair_reading':True},'eligible_for_manual_notation_review','large diameter readability')
 state({**x,'scale':None},'manual_missing_evidence','scale unknown')
 state({**x,'scale':None,'no_axial_section':True},'eligible_for_manual_notation_review','unknown scale but another confirmed basis')
 state({**x,'date':'2027-10-01'},'manual_edition_review','legacy after transition')
 f={**x,'edition':'2.318-2026','explicit_early_adoption':False,'axis_not_perpendicular_to_reference':False,'reference_curved_or_multiple_surfaces':False,'separated_elements_gap':False,'ambiguous_interpretation':False,'simplifies_graphics':True,'improves_readability':True,'all_parameters_unambiguous':True,'full_edition_reviewed':False}
 state(f,'future_edition_not_selected','new edition not default')
 f['explicit_early_adoption']=True
 state(f,'research_only_full_text_unconfirmed','no verified full future source')
 for k in ('axis_not_perpendicular_to_reference','reference_curved_or_multiple_surfaces','separated_elements_gap','ambiguous_interpretation'):
  state({**f,k:True},'full_notation_required_research','excluded '+k)
 for k in ('simplifies_graphics','improves_readability','all_parameters_unambiguous'):
  state({**f,k:False},'full_notation_required_research','required '+k)
 state({**f,'axis_not_perpendicular_to_reference':None},'manual_missing_evidence','unknown reference normal')
 state({**f,'full_edition_reviewed':True},'eligible_for_manual_notation_review_research','all declared; not production')
 for typ,sym,value,key in [(6,'l2',12,'thread_length'),(3,'l3',4,'counterbore_depth'),(9,'l3',2,'pre_countersink_cyl_depth')]:
  a=semantic_length('2.318-81',typ,sym,value);assert a['semantic_key']==key
  new_sym={'thread_length':'l5','counterbore_depth':'l2','pre_countersink_cyl_depth':'l3'}[key]
  assert semantic_length('2.318-2026',typ,new_sym,value)['semantic_key']==key;tests.append({'case':'semantic transfer '+key,'old':sym,'new':new_sym,'value':value})
 assert semantic_length('2.318-81',6,'l2',12)['semantic_key']!=semantic_length('2.318-2026',6,'l2',12)['semantic_key']
 tests.append({'case':'same spelling l2 not same semantic field'})
 for item in [('2.318-81',8,'l3',4),('2.318-81',6,'l5',12),('2.318-2026',6,'l9',1),('2.318-81',6,'l2',0)]:
  try:semantic_length(*item)
  except ValueError:tests.append({'case':'invalid '+str(item),'rejected':True})
  else:raise AssertionError(item)
 print(json.dumps({'passed':len(tests),'cases':tests,'scope':'edition preflight only; 2026 research','manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
