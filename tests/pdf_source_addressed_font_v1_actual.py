"""Light actual enrolled-font regression: exact source PDFs, in-memory mutations only.
No report is written into the checkout. Do not count these as manufacturing verification.
"""
import argparse,sys,json,fitz
from pathlib import Path
P=Path(__file__).resolve();sys.path.insert(0,str(P.parents[1]/'scripts'))
from pdf_source_addressed_font import audit_cases,inspect_content,verify,sha,U
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=P.parents[1]);R=p.parse_args().root.resolve();out=audit_cases(R);assert out['status']=='SELECTED_SOURCE_ADDRESSED_DIAGNOSTIC_ONLY';expected={'selected_case_count':20,'observed_selected_case_count':20,'review_case_count':0,'selected_dimension_witness_count':85,'paired_caption_count':61,'directed_view_heading_count':10,'directed_sight_label_count':10,'observed_same_face_em_double_count':81,'review_em_relation_count':0,'unclassified_single_letter_traces_not_promoted':122};assert out['summary']==expected and not out['existing_font_screen_counts_modified'] and not out['manufacturing_release_allowed'] and not out['complete_normative_review'];D=next(x for x in out['cases']if x['id']=='СПУРВ.0386');d=next(x for x in D['label_witnesses']if x['text']=='Д-Д');assert d['same_face_em_ratio']==2 and d['full_outline_to_digit_height_diagnostic'][0]>2.3 and 1.99<d['body_top_to_digit_height_diagnostic'][0]<2.01
one=audit_cases(R,['0374']);assert one['summary']['selected_case_count']==1
for ids in (['0394'],['0374','0374']):
 try:audit_cases(R,ids)
 except ValueError:pass
 else:raise AssertionError('unregistered/duplicate scope accepted')
case=R/'verification/source-addressed-font-v1';b=(case/'0374-authority.json').read_bytes();pins=json.loads((case/'authority-pins.json').read_text());a=json.loads(b);f=R/'examples/hlr-0374/SPURV-0374.pdf';raw=f.read_bytes();assert sha(raw)==a['pdf_sha256'] and sha(b)==pins['0374-authority.json'];negative=[]
d=a['dimensions'][0];h=d['heads'][0];c=tuple(sum(v[i]for v in h)/3 for i in(0,1));L=d['line_segments'][0]['endpoints_mm'];l=tuple((x+y)/2 for x,y in zip(*L));label=a['labels'][0];x,y=label['baseline_mm']
for mode,box,expected in [('actual_arrow_mask',(c[0]-.45,c[1]-.45,c[0]+.45,c[1]+.45),'actual physical arrow head ink hidden'),('actual_dimension_line_mask',(l[0]-.7,l[1]-.4,l[0]+.7,l[1]+.4),'actual physical line ink hidden'),('actual_caption_mask',(x-15,y-10,x+15,y+2),'unsupported content operator')]:
 with fitz.open(stream=raw,filetype='pdf')as doc:
  doc[0].draw_rect(fitz.Rect(*(v*U for v in box)),color=None,fill=(1,1,1),overlay=True);bad=doc.tobytes(no_new_id=True)
 assert sha(bad)!=sha(raw)
 try:inspect_content(bad,a)
 except ValueError as e:assert expected in str(e) or (mode=='actual_arrow_mask' and 'actual physical line ink hidden'in str(e));why=str(e)
 else:raise AssertionError('FALSE PASS '+mode)
 try:verify(bad,b,pins['0374-authority.json'],R)
 except ValueError as e:assert 'PDF SHA mismatch'in str(e)
 else:raise AssertionError('public failed exact PDF guard')
 negative.append({'id':mode,'mutant_pdf_sha256':sha(bad),'private_physical_reason':why,'public_exact_sha_rejected':True})
print(json.dumps({'status':'LIGHT_ACTUAL_REGRESSION_OBSERVED','summary':out['summary'],'registry_sha256':out['current_registry_sha256'],'authority_pinmap_sha256':out['packaged_authority_pinmap_sha256'],'actual_original_mask_negatives':negative,'unknown_or_duplicate_scope_rejected':2,'D_tail_case':d,'manufacturing_release_allowed':False,'complete_normative_review':False},ensure_ascii=False,indent=2))
