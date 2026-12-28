"""Do not confuse a plan, partial check or mismatched report with completed batch."""
import tempfile,json,hashlib,copy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from batch_progress import assess
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'registry.json';q={'target_batch_size':2,'items':[{'id':'A','profile_candidate':'test-A'},{'id':'B','profile_candidate':'test-B'}]};a=dict(id='A',profile='test-A',pdf_sha256='pdf',cad_sha256='step',requirements_sha256='req');p.write_text(json.dumps({'sheets':[a]}));
 sha=hashlib.sha256(p.read_bytes()).hexdigest();r={'manufacturing_release_allowed':False,'complete_normative_review':False,'manifest_sha256':sha,'source_snapshot_sha256':'test-only','verified_training_sheets':1,'sheets':[dict(a,status='passed')]}
 assert assess(q,p)['verified']==0 and assess(q,p)['registered']==1
 assert assess(q,p,r)['verified']==1
 changes=[lambda x:x.update(manifest_sha256='old'),lambda x:x.update(manufacturing_release_allowed=True),lambda x:x.update(complete_normative_review=True),lambda x:x['sheets'][0].update(pdf_sha256='x'),lambda x:x['sheets'][0].update(profile='x'),lambda x:x['sheets'][0].update(status='blocked'),lambda x:x.update(sheets=[]),lambda x:x.update(verified_training_sheets=2),lambda x:x['sheets'].append(x['sheets'][0].copy())]
 for mutate in changes:
  x=copy.deepcopy(r);mutate(x);z=assess(q,p,x);assert z['verified']==0 and z['errors'],z
print('PASS: plan and partial/stale/rebound report never claimed verified; 9 negatives')
