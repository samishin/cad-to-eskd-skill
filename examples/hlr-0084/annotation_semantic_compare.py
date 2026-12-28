"""Specific semantic delta against the accepted roughness leaf, not OCR inference."""
import json,sys
from pathlib import Path
a,b=map(Path,sys.argv[1:3])
x=json.loads((a/'annotations.json').read_text());y=json.loads((b/'annotations.json').read_text())
assert len(x['objects'])==len(y['objects'])==74 and x['counts']==y['counts']
assert x['source']['step_sha256']==y['source']['step_sha256'] and x['source']['requirements_sha256']==y['source']['requirements_sha256']
assert y['source']['supersedes_pdf_sha256']==x['source']['pdf_sha256']
arr=[]
for i,(p,q) in enumerate(zip(x['arrow_tips'],y['arrow_tips'])):
 assert {k:v for k,v in p.items() if k!='seqno'}=={k:v for k,v in q.items() if k!='seqno'}
 if p['seqno']!=q['seqno']:arr.append(i)
changes={}
for p,q in zip(x['objects'],y['objects']):
 assert p['id']==q['id']
 k=[k for k in sorted(p.keys()|q.keys()) if p.get(k)!=q.get(k)]
 if k:changes[p['id']]=k
 for field in ('fields','geometry_ref','requirement_refs','source_values','printed_text_parts','arrow_ids','span_ids','symbol_anchor_mm'):
  assert p.get(field)==q.get(field),(p['id'],field)
assert set(changes)=={'mount_y_pitch','left_bore','mount_bores'},changes
spans={}
for i,(p,q) in enumerate(zip(x['ocr_spans'],y['ocr_spans'])):
 assert (p['text'],p['id'],p['direction'])==(q['text'],q['id'],q['direction'])
 k=[k for k in sorted(p.keys()|q.keys()) if p.get(k)!=q.get(k)]
 if k:spans[str(i)]=k
assert [i for i,k in spans.items() if 'bbox_pt' in k]==['14','38']
assert [i for i,k in spans.items() if 'crop_sha256' in k]==['14','22','38']
u=(a/'labels.txt').read_text().splitlines();v=(b/'labels.txt').read_text().splitlines();yc=[i for i,(p,q) in enumerate(zip(u,v)) if p!=q];assert len(u)==len(v)==126 and yc==[12,24]
for ident in ('left_ra','right_ra','counterbore_ra','general_ra'):
 p=next(q for q in x['objects'] if q['id']==ident);q=next(q for q in y['objects'] if q['id']==ident);assert p==q
 assert all(x['ocr_spans'][i]['crop_sha256']==y['ocr_spans'][i]['crop_sha256'] for i in p['span_ids'])
res={'source_pdf_old':x['source']['pdf_sha256'],'source_pdf_new':y['source']['pdf_sha256'],'step_requirements_same':True,'objects_changed':changes,'ocr_spans_changed':spans,'all_52_arrow_geometry_and_address_records_identical':True,'arrow_pdf_seqno_only_changed':arr,'all_nominals_requirements_and_addresses_unchanged':True,'all_Ra_objects_and_ocr_crops_identical':True,'yolo_rows_changed_indices_zero_based':yc,'counts':y['counts']}
print(json.dumps(res,ensure_ascii=False,indent=2))
