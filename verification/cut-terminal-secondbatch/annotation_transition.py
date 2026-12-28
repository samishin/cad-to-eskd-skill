"""0059 exact regenerated annotation transition. Existing source and corpus unchanged."""
from pathlib import Path
import hashlib,json,sys,tempfile,shutil
H=Path(__file__).parent.resolve();BASE=H.parents[1]/'recovery/preview31-final318';NEW=H/'verification/annotation-current/0059';OLD=BASE/'verification/annotation-current/0059';ROOT=H/'examples/hlr-0059';sys.path.insert(0,str(H/'scripts/annotation_export'));from verify_bundle import check
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=lambda p:{str(q.relative_to(p)):sha(q)for q in sorted(p.rglob('*'))if q.is_file()}
a=json.loads((OLD/'annotations.json').read_text());b=check(NEW,ROOT);oa,nb=files(OLD),files(NEW);assert set(oa)==set(nb)
training=json.loads((BASE/'verification/training-current.json').read_text());old=next(v for v in training['samples'] if v['id']=='0059');assert old['bundle_files_sha256']==oa and old['annotation_sha256']==sha(OLD/'annotations.json') and old['source_pdf_sha256']==a['source']['pdf_sha256']
for k in ('requirements_sha256','step_sha256','related_specification_sha256'):assert a['source'][k]==b['source'][k]
assert a['source']['pdf_sha256']!=b['source']['pdf_sha256'];assert b['source']['generator_sha256']['terminal_tick.py']==sha(ROOT/'terminal_tick.py') and b['source']['generator_sha256']['pdf_thread_section_witness.py']==sha(H/'scripts/pdf_thread_section_witness.py')
for k in ('schema_version','profile','designation','revision','part_group_id','split','training_only','manufacturing_release_allowed','counts','arrow_tips'):assert a[k]==b[k],k
# Compare all semantic geometries/addresses, only allow OCR crop sha if ink physically changed.
oldsp=a['ocr_spans'];newsp=b['ocr_spans'];assert len(oldsp)==len(newsp)
changed_crops=[]
for x,y in zip(oldsp,newsp):
 assert {k:v for k,v in x.items()if k!='crop_sha256'}=={k:v for k,v in y.items()if k!='crop_sha256'},('span semantic or geometry change',x['id'])
 if x['crop_sha256']!=y['crop_sha256']:changed_crops.append(x['id'])
changed_groups=[]
for x,y in zip(a['objects'],b['objects']):
 X={k:v for k,v in x.items()if k!='grouped_ocr'};Y={k:v for k,v in y.items()if k!='grouped_ocr'};assert X==Y,('object semantic or address change',x['id'])
 if 'grouped_ocr'in x:
  assert 'grouped_ocr'in y and {k:v for k,v in x['grouped_ocr'].items()if k!='sha256'}=={k:v for k,v in y['grouped_ocr'].items()if k!='sha256'}
  if x['grouped_ocr']['sha256']!=y['grouped_ocr']['sha256']:changed_groups.append(x['id'])
assert oa['labels.txt']==nb['labels.txt'] and oa['classes.txt']==nb['classes.txt'];delta=[k for k in oa if oa[k]!=nb[k]]
neg={}
try:check(OLD,ROOT)
except AssertionError as e:neg['stale_old_bundle']=str(e)
else:raise AssertionError('stale accepted')
with tempfile.TemporaryDirectory()as td:
 p=Path(td)/'bundle';shutil.copytree(NEW,p);j=json.loads((p/'annotations.json').read_text());j['arrow_tips'][0]['tip_mm'][0]+=.5;(p/'annotations.json').write_text(json.dumps(j))
 try:check(p,ROOT)
 except AssertionError as e:neg['wrong_arrow_address']=str(e)
 else:raise AssertionError('wrong arrow accepted')
row=dict(old);row.update(source_pdf_sha256=b['source']['pdf_sha256'],annotation_sha256=sha(NEW/'annotations.json'),bundle_files_sha256=nb,counts=b['counts']);o={'scope':'real 0059 annotation current exact regeneration; no OCR training or release','old_training_row':old,'new_training_row':row,'old_bundle_sha256':sha(OLD/'annotations.json'),'new_bundle_sha256':sha(NEW/'annotations.json'),'exporter_sha256':sha(H/'scripts/annotation_export/annotate.py'),'old_exporter_sha256':sha(BASE/'scripts/annotation_export/annotate.py'),'actual_same_semantic_objects':len(a['objects']),'actual_same_arrow_addresses':len(a['arrow_tips']),'actual_same_text_addresses':len(oldsp),'actual_changed_ocr_spans':changed_crops,'actual_changed_group_crops':changed_groups,'changed_files':delta,'negative_rejections':neg,'manufacturing_release_allowed':False,'complete_normative_review':False};(H/'verification/annotation-0059-terminal-transition.json').write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n');print('PASS annotation',b['counts'],delta,changed_crops,changed_groups)
