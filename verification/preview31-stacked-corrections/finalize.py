"""Bind only verified corrected leaves to their existing revision and registry rows."""
from pathlib import Path
import hashlib,json,copy
R=Path(__file__).parent;S=R/'stage';E=R/'evidence';O=R/'old-base'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def main():
 p=S/'examples/corpus-v1.json';reg=json.loads(p.read_text());old_registry_sha=sha(p);physical=json.loads((E/'full-correction-physical.json').read_text());transition=json.loads((E/'source-transition.json').read_text());changes=copy.deepcopy(transition['paths']);rows=[]
 for x in physical:
  i=x['id'];leaf=S/'examples'/f'hlr-{i}';old=O/'examples'/f'hlr-{i}';row=next(r for r in reg['sheets'] if r['id']=='СПУРВ.'+i);before=copy.deepcopy(row);report=leaf/'report.json';passport=leaf/'corpus-passport.json';d=json.loads(report.read_text());a=json.loads(passport.read_text());raw=json.loads((leaf/'requirements.json').read_text())
  assert a['revision']==raw['revision']=='01' and a['manufacturing_release_allowed'] is False and d['manufacturing_release_allowed'] is False
  assert x['old_pdf_sha256']==a['pdf_sha256']==before['pdf_sha256'] and x['new_pdf_sha256']==sha(leaf/f'SPURV-{i}.pdf')
  assert x['step_sha256']==a['step_sha256']==before['cad_sha256']==sha(leaf/f'SPURV-{i}.step')==sha(old/f'SPURV-{i}.step')
  assert x['requirements_sha256']==a['profile_requirements_sha256']==sha(leaf/'requirements.json')==sha(old/'requirements.json')
  assert x['actual_old_pdf_rejected_by_current_profile'].startswith('stacked deviation') and all(z['outside']==0 for z in x['locality'])
  key='mutations_rejected' if i!='0215' else 'negatives';prior=len(d[key]);assert prior=={'0102':32,'0132':63,'0215':48}[i]
  if i!='0215':assert d['pdf_byte_identical'] and d['step_semantically_rechecked'] and d['sha256'][f'SPURV-{i}.pdf']==x['new_pdf_sha256']
  else:assert d['exact_pdf_repeat'] and d['pdf_sha256']==x['new_pdf_sha256']
  d['historical_tight_baseline_negative']={'old_pdf_sha256':x['old_pdf_sha256'],'rejected_by_current_profile':x['actual_old_pdf_rejected_by_current_profile'],'independent_old_baseline_mm':x['independent_old_baseline_mm'],'independent_new_baseline_mm':x['independent_new_baseline_mm']}
  # Keep the native report's negative list/count semantics and the extra archived PDF test explicit, not disguised as an existing profile mutation.
  d['profile_negative_count']=prior;d['total_negative_count_including_historical_pdf']=prior+1;d['revision']='01';d['correction_physical_evidence_sha256']=sha(E/'full-correction-physical.json');write(report,d)
  assert sha(passport)==before['requirements_sha256'];a['pdf_sha256']=x['new_pdf_sha256'];write(passport,a)
  row['pdf_sha256']=x['new_pdf_sha256'];row['requirements_sha256']=sha(passport)
  for n in ('report.json','corpus-passport.json'):
   k=f'examples/hlr-{i}/{n}';changes[k]={'old_sha256':sha(old/n),'new_sha256':sha(leaf/n)}
  rows.append({'id':row['id'],'revision':'01','old':before,'new':row,'old_report_sha256':sha(old/'report.json'),'new_report_sha256':sha(report),'profile_negative_count':prior,'actual_historical_pdf_negative_count':1,'total_negative_count':prior+1,'exact_pdf_replay':True})
 write(p,reg);write(E/'registry-transition.json',{'base_registry_sha256':old_registry_sha,'new_local_registry_sha256':sha(p),'rows':rows,'changed_paths':changes,'new_sheet_count':0,'manufacturing_release_allowed':False,'status':'three_corrected_full_profile_and_physical_pass'})
 print([(r['id'],r['profile_negative_count'],r['total_negative_count'])for r in rows])
if __name__=='__main__':main()
