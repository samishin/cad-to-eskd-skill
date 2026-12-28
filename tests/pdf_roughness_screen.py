"""Conservative vector screen regressions; no normative release assertion."""
from pathlib import Path
import sys,json,tempfile,copy,fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from pdf_roughness_screen import screen,classify,scan_registry

def result(p):
    with fitz.open(p) as d:return screen(d[0])

def check():
    registry=json.loads((ROOT/'examples/corpus-v1.json').read_text()); by={r['id']:r for r in registry['sheets']}
    wanted=('0059','0060','0136','0139','0140','0143')
    for i in wanted:
        x=result(ROOT/by['СПУРВ.'+i]['pdf']); assert classify(x)=='WITNESS_SHARED_STYLE_RATIO',(i,classify(x)); assert x['local_shared_witnesses']
        c=copy.deepcopy(x);c['upper_right'][0]['main']['h']/=1.5;assert classify(c)=='REVIEW_GENERAL_OR_BRACKET_RATIO'
        c=copy.deepcopy(x);c['upper_right'][0]['bracket_candidates'][0]['width']*=1.5;assert classify(c)=='REVIEW_GENERAL_OR_BRACKET_RATIO'
        c=copy.deepcopy(x);c['local_shared_witnesses']=[];assert classify(c)=='REVIEW_LOCAL_WITNESS_NOT_IDENTIFIED'
    assert classify(result(ROOT/by['СПУРВ.0090']['pdf']))=='REVIEW_PROCESS_SPECIFIC_SYMBOL'
    assert classify({'upper_right':[],'local_shared_witnesses':[]})=='UNKNOWN_NO_PRINTED_RA_CANDIDATE'
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'wrong.json'; r=copy.deepcopy(by['СПУРВ.0059']);r['pdf_sha256']='0'*64;p.write_text(json.dumps({'sheets':[r]}))
        try:scan_registry(ROOT,p)
        except ValueError:pass
        else:raise AssertionError('stale PDF must fail closed')
    return {'passed':27,'scope':'6 real fixed symbols, 18 synthetic screen mutations, process-specific, UNKNOWN, stale hash','production_allowed':False}
if __name__=='__main__':print(json.dumps(check(),ensure_ascii=False,indent=2))
