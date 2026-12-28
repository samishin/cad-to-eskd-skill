"""Independent actual fixed-link catalogue review; no registry expansion or production release."""
from pathlib import Path
import copy,json,hashlib
from check import ROOT,detail_catalog,check_spec
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def expected():
 r=json.loads((ROOT/'report.json').read_text())
 return detail_catalog(ROOT/'SPURV-0365.step',ROOT/'alternate-B.step',ROOT/'P1.step',ROOT/'P2.step',ROOT/'P1.pdf',ROOT/'P2.pdf',r['geometry'])
def check_link(value):
 assert value==expected(),'exact actual XCAF/detail PDF/STEP link, format, identity and count scope'
 check_spec(ROOT/'specification.pdf')
 return True
if __name__=='__main__':
 p=ROOT/'detail-links.json';r=json.loads(p.read_bytes());assert check_link(r)
 neg=[]
 for name,change in [
  ('wrong_format',lambda q:q['rows'][0].update(actual_format='А3')),
  ('wrong_designation',lambda q:q['rows'][0].update(designation='СПУРВ.0365.002')),
  ('wrong_linked_pdf_hash',lambda q:q['rows'][0].update(pdf_sha256=q['rows'][1]['pdf_sha256'])),
  ('wrong_source_step_hash',lambda q:q.update(source_A_sha256=q['source_B_sha256'])),
  ('wrong_XCAF_address',lambda q:q['rows'][0]['source_occurrences']['A'].update(address=['0:1:1:1','0:1:1:1:2'])),
  ('wrong_state_transform',lambda q:q['rows'][1]['source_occurrences']['B'].update(matrix=q['rows'][1]['source_occurrences']['A']['matrix'])),
  ('false_release',lambda q:q['rows'][1].update(manufacturing_release_allowed=True)),
  ('false_extra_registry_count',lambda q:q['rows'][1].update(counts_as_additional_registry_sheet=True))]:
  z=copy.deepcopy(r);change(z)
  try:check_link(z)
  except (AssertionError,ValueError) as e:neg.append({'mutation':name,'reason':str(e)})
  else:raise AssertionError(('accepted wrong link',name))
 out={'scope':'actual stored link catalogue plus actual specification format/identity; metadata negatives only, not additional geometry sheets','detail_links_sha256':sha(p),'actual_linked_details':2,'additional_registry_count':0,'negative_rejections':neg,'manufacturing_release_allowed':False}
 (ROOT/'detail-link-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
