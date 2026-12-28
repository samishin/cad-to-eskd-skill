"""Fast exact-source and selected-text preflight before a costly CAD corpus run.

This is not a complete normative checker and never releases manufacturing KD.
"""
from pathlib import Path
import argparse,json,sys
from release_status import registry_snapshot,annotation_status,spec_screen_status,Invalid
from pdf_text_normcheck import inspect

def run(root,registry,annotations,spec_screen):
    root=root.resolve();result={'scope':'preflight only: current manifest and linked sources, selected text review; no CAD verification','manufacturing_release_allowed':False,'errors':[]}
    try:
        s=registry_snapshot(root,registry)
        result['registered']=len(s['rows']);result['manifest_sha256']=s['registry_sha256']
        result['annotation']=annotation_status(annotations,root,s)['status']
        result['spec_screen']=spec_screen_status(spec_screen,s)['status']
    except (Invalid,OSError,ValueError,TypeError,KeyError) as e:
        result['errors'].append({'area':'exact_source_preflight','reason':str(e)})
    else:
        findings=[]
        for sid,row in s['rows'].items():
            for f in inspect(root/row['pdf']):findings.append({'id':sid,**f})
        result['text_review_items']=findings
        # A screen flag is a request for review, not a normative defect;
        # do not silently certify the candidate or start the costly job.
        if findings:result['errors'].append({'area':'selected_text_review','reason':'Review explicit findings before strict run; absence is not full normative conformity'})
    result['state']='READY_FOR_STRICT_PROFILE_RUN' if not result['errors'] else 'REVIEW_OR_BLOCKED'
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--root',type=Path,required=True);a.add_argument('--registry',type=Path);a.add_argument('--annotations',type=Path);a.add_argument('--spec-screen',type=Path);x=a.parse_args()
    base=x.root
    try:r=run(base,x.registry or base/'examples/corpus-v1.json',x.annotations or base/'verification/training-current.json',x.spec_screen or base/'verification/spec-form2-current.json')
    except (Invalid,OSError,TypeError,KeyError,ValueError,RuntimeError) as exc:r={'state':'REVIEW_OR_BLOCKED','errors':[{'area':'selected_text_review','reason':str(exc)}],'manufacturing_release_allowed':False}
    print(json.dumps(r,ensure_ascii=False,indent=2));sys.exit(0 if r['state']=='READY_FOR_STRICT_PROFILE_RUN' else 2)
