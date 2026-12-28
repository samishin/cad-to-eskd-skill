"""Exact current 0063 planar datum passport; no general schema weakening."""
from pathlib import Path
import hashlib,json
PREVIOUS='c3dd3779131ee450486f7778f7c81c7f8a1e4d6954dce628b0b83c6017aec12d'
CURRENT='e867fdcc384ad0f6df847d28fa74e98a82dcd19df60445564a0b4747d9cde6fd'
STEP='78fb561ae65d5c0c36ddb4488016cbdfe9c0f448ab310a1c0b0bfe31c62326a0'
RAW='d325064442c0a72fc09a4babf1c3e431540fde066f25ed6c223eed22bf384694'
PRIOR_PASSPORT='ab587581463bcd8f59c383e5daa87508829ed56de145130d2884e64bace1db1c'
CURRENT_PASSPORT='3e1a38c908e4caae6740a4692b39bff6548d4808c0c997aeeac7dcdbe69d66a0'
REPORT='27028b44e1d587e797a379a90d180d8904cc1d6d9ee4e20f4db198569701ce3f'
ANN='54779eb5399a53a51f921e1f0e9e6e35d14523fb34750d03a7d336af21f7c77a'
PRIOR_ANN='2a0fd994fa3d4ad64bee9eb50c4468d1925f487b05eafb8d61c6395998fa4c43'
ROOT='verification/datum-0063'
PROOFS={'prior.pdf':PREVIOUS,'prior-passport.json':PRIOR_PASSPORT,'prior-profile-report.json':'62d4729f0eaa16c46925a23c30d79a2d78a9f521051798f146bec150fb90a110','prior-annotations.json':PRIOR_ANN,'current-annotation.json':ANN,'datum-locality.json':'7931deabebb22a9cc0c7bd1fb69983c459b86ab5deedfa851f0337abb85e9f38','annotation-semantic-compare.json':'3c9568c1872b7ade407a859f95873900bc4c21204529a3f2f26586aec1b6d69c','annotation-negatives.json':'290d2da1b1b75505be6bf806c874407bb477d6cd75af1039765063a8909f6ee5','registry-transition.json':'72ed7c785a32054b12f6e4aba7c489effdb48225ce3e6ebc8cd2fef67c6efef8','annotation-summary-transition.json':'0eae478ec9c28862bf735d049fd33ffc7783165a5d011da8d0d5368496f9a8fa','bundle-check-transition.json':'c14e616406ad5d482cb3e12e8343cc60dff497dacea42bf196be56b0410a6db8'}
def need(v,detail):
 if not v:raise ValueError('0063 exact planar datum correction: '+detail)
def sha(p):
 p=Path(p);need(p.is_file() and not p.is_symlink(),'missing or linked proof '+str(p.name));return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def validate(root,folder,step,pdf,req,p,expected):
 root=Path(root).resolve();folder=Path(folder).resolve();need(folder==root/'examples/hlr-0063','wrong fixed folder');need(p.get('designation')=='СПУРВ.0063' and p.get('profile')=='asymmetric_t_slot','wrong fixed identity');need(sha(step)==STEP and sha(pdf)==CURRENT and sha(req)==RAW,'current source binding mismatch')
 v=root/ROOT
 for n,h in PROOFS.items():need(sha(v/n)==h,'wrong exact proof '+n)
 need(read(v/'prior-passport.json')=={**expected,'pdf_sha256':PREVIOUS},'prior exact legacy passport mismatch')
 report=folder/'report.json';need(sha(report)==REPORT,'wrong exact current report');a=read(report);need(a['manufacturing_release_allowed'] is False and len(a['negative_rejections'])==25 and a['sha256']=={'SPURV-0063.step':STEP,'SPURV-0063.pdf':CURRENT,'requirements.json':RAW},'wrong current report bindings or count')
 loc=read(v/'datum-locality.json');w=loc['witness'];need(loc['old_pdf_sha256']==PREVIOUS and loc['new_pdf_sha256']==CURRENT and loc['one_vector_path_changed'] and loc['all_text_unchanged'] and set(loc['raster'])=={'300','600'} and all(x['changed_pixels']>0 and x['outside_approved_box']==0 for x in loc['raster'].values()) and w['datum']=='А' and w['base_support_mm']==[[405.3,279],[408.7,279]] and w['apex_mm']==[407,282.1] and w['physical_ink_stations']==8,'physical planar datum witness mismatch')
 sem=read(v/'annotation-semantic-compare.json');counts=sem['counts'];need(sem['old_pdf_sha256']==PREVIOUS and sem['new_pdf_sha256']==CURRENT and sem['old_annotation_sha256']==PRIOR_ANN and sem['new_annotation_sha256']==ANN and sem['changed_object_ids']==['datum_A'] and sem['unchanged_other_objects']==69 and sem['actual_datum_added_metadata']==w and all(sem[k] is True for k in ('all_ocr_spans_and_crops_equal','all_arrow_tips_and_operator_seqnos_equal','all_text_operator_seqnos_equal')) and counts['objects']==70 and counts['ocr_spans']==74 and counts['arrows']==37 and counts['yolo_rows']==107,'exact annotation semantics mismatch')
 neg=read(v/'annotation-negatives.json');need(neg['negative_count']==len(neg['negative_rejections'])==7 and neg['manufacturing_release_allowed'] is False,'annotation negative proof mismatch')
 oldann=read(v/'prior-annotations.json');ann=read(v/'current-annotation.json');need(oldann['source']['pdf_sha256']==PREVIOUS and ann['source']['pdf_sha256']==CURRENT and oldann['counts']==ann['counts']==counts and oldann['source']['step_sha256']==ann['source']['step_sha256']=={'SPURV-0063.step':STEP} and ann['source']['requirements_sha256']==RAW and ann['source']['supersedes_pdf_sha256']==PREVIOUS and ann['manufacturing_release_allowed'] is False,'annotation source mismatch')
 t=read(v/'registry-transition.json');need(t['before']['pdf_sha256']==PREVIOUS and t['before']['requirements_sha256']==PRIOR_PASSPORT and t['after']['pdf_sha256']==CURRENT and t['after']['requirements_sha256']==CURRENT_PASSPORT and t['after']['cad_sha256']==t['before']['cad_sha256']==STEP,'registry transition binding mismatch')
 q=read(v/'annotation-summary-transition.json');b=read(v/'bundle-check-transition.json');need(q['before']['source_pdf_sha256']==PREVIOUS and q['after']['source_pdf_sha256']==CURRENT and q['after']['annotation_sha256']==ANN and q['after']['counts']==q['before']['counts']==counts and q['after']['bundle_path']==b['after']['bundle_path']==ROOT+'/annotation/0063' and q['after']['bundle_files_sha256']==b['after']['files_sha256'] and b['after']['pdf_sha256']==CURRENT and b['after']['reproduced_and_verified'] is True,'annotation transition binding mismatch')
 return {**expected,'report_sha256':REPORT,'datum_locality_sha256':PROOFS['datum-locality.json'],'annotation_sha256':ANN,'annotation_semantic_compare_sha256':PROOFS['annotation-semantic-compare.json'],'annotation_negative_audit_sha256':PROOFS['annotation-negatives.json'],'datum_correction_supersedes_pdf_sha256':PREVIOUS}
