"""Planning-only progress of a batch; never certifies manufacturing or recreates full verification."""
import argparse,hashlib,json
from pathlib import Path

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def unique(rows,label):
    out={}
    for r in rows:
        k=r['id']
        if k in out:raise ValueError(f'{label}: duplicate {k}')
        out[k]=r
    return out

def assess(queue,registry_path,report=None):
    m=json.loads(registry_path.read_text()); rows=unique(m['sheets'],'registry'); planned=unique(queue['items'],'plan')
    if len(planned)!=queue['target_batch_size'] or not planned:raise ValueError('incomplete batch plan')
    verified=set(); source='NOT_PROVIDED';errors=[]
    if report is not None:
        try:
            if report['manufacturing_release_allowed'] is not False or report['complete_normative_review'] is not False:raise ValueError('unsupported claim')
            if report['manifest_sha256']!=sha(registry_path) or not report['source_snapshot_sha256']:raise ValueError('report not bound to current registry')
            rr=unique(report['sheets'],'report')
            if set(rr)!=set(rows):raise ValueError('partial or extra rows')
            if any(r['status']!='passed' or r['pdf_sha256']!=rows[k]['pdf_sha256'] or r['cad_sha256']!=rows[k]['cad_sha256'] or r['requirements_sha256']!=rows[k]['requirements_sha256'] or r['profile']!=rows[k]['profile'] for k,r in rr.items()):raise ValueError('row mismatch or incomplete strict run')
            if report['verified_training_sheets']!=len(rr):raise ValueError('wrong verified count')
            verified=set(rr); source='REPORTED_STRICT_SNAPSHOT_MATCH'
        except (ValueError,TypeError,KeyError) as e: source='BLOCKED_REPORT'; errors.append(str(e));verified=set()
    results=[]
    for k,item in planned.items():
        r=rows.get(k); planned_profile=item.get('profile_candidate') or item.get('profile') or item.get('profile_name')
        results.append({'id':k,'title':item.get('title'),'status':'verified_in_report' if k in verified else 'registered_pending_full_report' if r else 'planned_not_registered','planned_profile':planned_profile,'registered_profile':r.get('profile') if r else None})
    return {'scope':'Planning progress from supplied report only; run release_status.py separately to validate source snapshot and proofs; no manufacturing or independent conformity claim.','manufacturing_release_allowed':False,'target':len(planned),'registered':sum(r['id'] in rows for r in results),'verified':sum(r['id'] in verified for r in results),'report_state':source,'errors':errors,'items':results}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('queue',type=Path);p.add_argument('registry',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();q=assess(json.loads(a.queue.read_text()),a.registry,json.loads(a.report.read_text()) if a.report else None);print(json.dumps(q,ensure_ascii=False,indent=2));raise SystemExit(2 if q['errors'] else 0)
