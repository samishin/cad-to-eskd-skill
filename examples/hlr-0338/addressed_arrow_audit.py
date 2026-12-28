"""Actual addressed horizontal dimension-arrow physical ink, not all PDF arrows."""
import copy,json,tempfile,hashlib
from pathlib import Path
import fitz
from arrow_style import U,verify
from drawing import HD,THREAD
from geometry import ROOT,sha

def run(pdf):
    specs=[]
    for i,(l,r,y,_,_,label) in enumerate(HD+[THREAD]):
        specs.extend({'id':f'dim{i+1}/{label}/{side}','tip_mm':[x,y],'sign':sg} for side,x,sg in [('left',l,-1),('right',r,1)])
    declaration={'scope':'addressed-horizontal-filled-dimension-arrows','pdf_sha256':sha(pdf),'arrows':specs}
    r=verify(pdf,declaration);assert r['selected_screen_clear'] and r['selected']==14,r
    results={}
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/'masked.pdf'
        x,y=specs[0]['tip_mm']
        # Actual source vector retained; only upper wing and part of lower wing are white-masked.
        with fitz.open(pdf) as doc:
            p=doc[0]
            for a in [[x-.2,y-.8,x+3,y-.11],[x-.2,y+.11,x+1.69,y+.8],[x+2.37,y+.11,x+3,y+.8],[x+1.69,y+.43,x+2.37,y+.8]]:
                p.draw_rect(fitz.Rect(*(v*U for v in a)),color=None,fill=(1,1,1),overlay=True)
            doc.save(target,no_new_id=True)
        q=copy.deepcopy(declaration);q['pdf_sha256']=sha(target);a=verify(target,q)
        assert not a['selected_screen_clear'] and 'ARROW_FILL_NOT_VISIBLE' in a['rows'][0]['issues'],a
        results['actual_partial_mask']={'pdf_sha256':sha(target),'selected_arrow':a['rows'][0]}
        q=copy.deepcopy(declaration);q['arrows'].append({'id':'near_reuse','tip_mm':[x+.01,y],'sign':-1});a=verify(pdf,q)
        assert not a['selected_screen_clear'] and 'PHYSICAL_TRIANGLE_REUSED' in a['rows'][-1]['issues']
        results['same_actual_triangle_reused']={'selected_arrow':a['rows'][-1]}
    return {'pdf_sha256':sha(pdf),'checker_sha256':sha(ROOT/'arrow_style.py'),'declaration':declaration,'actual':r,'negatives':results,'manufacturing_release_allowed':False}

if __name__=='__main__':
    r=run(ROOT/'SPURV-0338.pdf')
    (ROOT/'addressed-arrow-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print('PASS',r['actual']['selected'],list(r['negatives']))
