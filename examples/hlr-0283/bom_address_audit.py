"""Cross-bind actual XCAF path/definition to each spec/CSV row without relying on count."""
import json,re,csv,copy
from pathlib import Path
from geometry import ROOT,R
from assembly_intake import read_inventory
from check_model import sha
STEP=ROOT/'SPURV-0283.step';CSV=ROOT/'occurrences.csv'
def audit(inv,r,csv_rows):
 groups={};defs={}
 leaves=[x for x in inv['occurrences'] if x['kind']=='leaf']
 for leaf in leaves:
  name=leaf['occurrence_name_observed'];m=re.match(r'^P([1-6])_',name);assert m
  pos=int(m[1]);groups.setdefault(pos,[]).append(name);defs.setdefault(leaf['definition_label'],set()).add(pos)
 assert len(defs)==6 and all(len(x)==1 for x in defs.values()) and len({tuple(x['address_xcaf']) for x in leaves})==7
 rows=r['parts'];assert len(rows)==6 and len({x['designation'] for x in rows})==6
 result=[]
 for row in rows:
  pos=row['position'];assert row['designation']==f'СПУРВ.0283.{pos:02d}'
  assert sorted(row['occurrences'])==sorted(groups[pos]) and row['quantity']==len(groups[pos])
  each=[x for x in leaves if x['occurrence_name_observed'] in groups[pos]]
  assert len({x['definition_label'] for x in each})==1
  for x in each:result.append({'position':pos,'designation':row['designation'],'occurrence_name':x['occurrence_name_observed'],'path':x['address_xcaf'],'definition':x['definition_label']})
 expected=sorted((str(x['position']),x['occurrence_name'],x['designation']) for x in result)
 assert sorted(tuple(x) for x in csv_rows)==expected
 return result
if __name__=='__main__':
 inv=read_inventory(STEP)
 with CSV.open(encoding='utf-8-sig') as f:rows=list(csv.reader(f,delimiter=';'))[1:]
 res=audit(inv,R,rows);neg=[]
 for mut in ['swap_same_quantity_occurrences','swap_definition_alias','swap_csv_address','wrong_designation']:
  q=copy.deepcopy(R);i=copy.deepcopy(inv);c=copy.deepcopy(rows)
  if mut=='swap_same_quantity_occurrences':q['parts'][2]['occurrences'],q['parts'][3]['occurrences']=q['parts'][3]['occurrences'],q['parts'][2]['occurrences']
  if mut=='swap_definition_alias':
   leaves=[x for x in i['occurrences'] if x['kind']=='leaf'];a=next(x for x in leaves if x['occurrence_name_observed']=='P5_SPACER_1');b=next(x for x in leaves if x['occurrence_name_observed']=='P6_SPACER_2');a['definition_label']=b['definition_label']
  if mut=='swap_csv_address':c[3][1],c[4][1]=c[4][1],c[3][1]
  if mut=='wrong_designation':q['parts'][2]['designation']='СПУРВ.0283.04'
  try:audit(i,q,c)
  except AssertionError:neg.append({'mutation':mut,'rejected':True})
  else:raise AssertionError(('accepted wrong BOM address',mut))
 p={'step_sha256':sha(STEP),'requirements_sha256':sha(ROOT/'requirements.json'),'occurrences_csv_sha256':sha(CSV),'actual_address_bindings':res,'negative_controls':neg}
 (ROOT/'bom-address-audit.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n');print(p)
