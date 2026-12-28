"""Scoped actual A0 paper06 positive and explicit mode rejection; default old shape exact."""
from pathlib import Path
import sys,tempfile,fitz
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
# In isolated review, module lives alongside this test; installed test imports scripts.
sys.path.insert(0,str(Path(__file__).parent));sys.path.insert(0,str(ROOT/'scripts'))
import importlib.util
local=Path(__file__).with_name('pdf_form1_aux_gate.py');ifile=local if local.is_file() else ROOT/'scripts/pdf_form1_aux_gate.py'
sp=importlib.util.spec_from_file_location('a0gate',ifile);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);review=m.review;U=m.U
p=ROOT/'examples/hlr-0301/SPURV-0301.pdf';a=review(p,'СПУРВ.0301',field26_width_mode='paper_06',paper_format_mode='a0_paper06');assert a['paper_mm']==[1189,841] and a['ink_line_witnesses']==351 and a['paper_format_mode']=='a0_paper06'
def fail(fn,code):
 try:fn()
 except ValueError as e:assert code in str(e),str(e)
 else:raise AssertionError('unexpected pass')
fail(lambda:review(p,'СПУРВ.0301',field26_width_mode='paper_06'),'FORM1_AUX_SCOPE')
fail(lambda:review(p,'СПУРВ.0301',paper_format_mode='a0_paper06'),'FORM1_AUX_SCOPE')
fail(lambda:review(p,'СПУРВ.0300',field26_width_mode='paper_06',paper_format_mode='a0_paper06'),'FORM1_AUX_AUTHORITY')
fail(lambda:review(ROOT/'examples/hlr-0253/SPURV-0253.pdf','СПУРВ.0253',field26_width_mode='paper_06',paper_format_mode='a0_paper06'),'FORM1_AUX_SCOPE')
with tempfile.TemporaryDirectory() as td:
 q=Path(td)/'masked.pdf'
 with fitz.open(p) as d:d[0].draw_rect(fitz.Rect(*(v*U for v in (21,6,89,18))),color=None,fill=(1,1,1),overlay=True);d.save(q)
 fail(lambda:review(q,'СПУРВ.0301',field26_width_mode='paper_06',paper_format_mode='a0_paper06'),'FORM1_AUX_INK')
# Baseline default response must be byte-equivalent in meaning, not add field to existing packages.
m0=importlib.util.spec_from_file_location('oldgate',ROOT/'scripts/pdf_form1_aux_gate.py');old=importlib.util.module_from_spec(m0);m0.loader.exec_module(old)
for sid,mode in [('0250','digital'),('0253','paper_06')]:
 q=ROOT/f'examples/hlr-{sid}/SPURV-{sid}.pdf';x=review(q,'СПУРВ.'+sid,field26_width_mode=mode);assert x==old.review(q,'СПУРВ.'+sid,field26_width_mode=mode) and 'paper_format_mode' not in x
print('A0 actual 1 positive / 5 explicit negatives; default digital and paper06 exact output unchanged')
