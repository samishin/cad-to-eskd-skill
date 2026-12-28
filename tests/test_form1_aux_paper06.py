"""Explicit .60 mm graph26 source mode, not broadening default live digital gate."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_form1_aux_gate import review
def nonmatch(sid,mode):
 try:review(ROOT/'examples'/f'hlr-{sid}'/f'SPURV-{sid}.pdf','СПУРВ.'+sid,field26_width_mode=mode)
 except ValueError as ex:assert 'FORM1_AUX_LINE' in str(ex),str(ex)
 else:raise AssertionError('wrong source width accepted')
for sid in ('0249','0253'):
 p=ROOT/'examples'/f'hlr-{sid}'/f'SPURV-{sid}.pdf'
 a=review(p,'СПУРВ.'+sid,field26_width_mode='paper_06');assert a['status']=='CHECKED_SELECTED_GRAPH19_26' and a['field26_width_mode']=='paper_06'
 nonmatch(sid,'digital')
nonmatch('0250','paper_06')
print('2 paper positives, 3 mismatched source mode negatives, default digital unchanged')
