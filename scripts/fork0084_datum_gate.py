"""One exact current 0084 planar-datum correction, preserving prior glyph proof.
No alternate current passport, no generic normalization or manufacturing claim.
"""
from pathlib import Path
import hashlib,json,tempfile,shutil
import fork0084_glyph_gate as old
PREVIOUS=old.FINAL
FINAL='b3dc996b17159fa63490840995933ac1601e935549dcb63c19c2d6f0c25fe0b1'
REPORT='ed5c7a68c7cf3191f541bb6f0832b40759405212902d018f7200680015549dc5'
PRIOR_PASSPORT='7c14f32e03898ce03f96c2d05802795a1e9b489f8d13e523c5390b77d65a11d0'
PASSPORT='24707900de79856d9e4a708d9727bd65ffda0370d3d4d9c6a983539433f74efd'
ROOT='verification/datum-correction-0084'
PROOFS={
 'physical_locality_report_sha256':('proof/0084-datum-locality.json','c572c8422d49ddfef771d9fa93bd4117d2d981f27d4b31a18dc176b250091502'),
 'annotation_semantic_compare_sha256':('proof/0084-ann-semantic.json','e778585ab0bd41e4e89ebe8be4d4f095774e7ee5a392b34d93b8313674d97ee3'),
 'annotation_negatives_sha256':('results/0084-annotation-negatives.json','43e20d258780af3098da5a463a035174a25219caaf3ec56e5129bf2fedc54985'),
 'registry_transition':('proof/0084-registry-transition.json','eff07a4f9d9e5118811d707c6286f7df7bd42d443662db7934b9fc42fc39b22a'),
 'training_transition':('proof/0084-training-transition.json','830078ac0178a79e4b8d0d8bc7aa38153cb65e998264f3ac9eda2e4355e967b9'),
}
def need(v,detail):
 if not v:raise ValueError('0084 exact planar datum correction: '+detail)
sha=old.sha;read=old.read
def validate(root,folder,step,pdf,req,p,expected):
 root=Path(root).resolve();folder=Path(folder).resolve();need(folder==root/'examples/hlr-0084','wrong fixed folder')
 need(p.get('designation')=='СПУРВ.0084' and p.get('profile')=='asymmetric_bore_fork_support','wrong fixed identity')
 need(p.get('supersedes_pdf_sha256')==PREVIOUS and p.get('visual_readability_review')==old.REVIEW,'wrong predecessor or scope')
 need(sha(step)==old.STEP and sha(pdf)==FINAL and sha(req)==old.RAW,'current source binding mismatch')
 vp=root/ROOT;prior=vp/'prior-glyph';need(sha(prior/'SPURV-0084.pdf')==PREVIOUS and sha(vp/'proof/0084-old-replay.pdf')==PREVIOUS and sha(vp/'original/SPURV-0084.pdf')==PREVIOUS,'wrong prior actual PDF')
 need(sha(prior/'report.json')==old.REPORT and sha(prior/'corpus-passport.json')==PRIOR_PASSPORT,'wrong prior report/passport')
 # Re-run the exact historical validator on archived previous immutable bytes.
 # Only a temporary review root; live source records are never overwritten.
 with tempfile.TemporaryDirectory() as td:
  r=Path(td);f=r/'examples/hlr-0084';f.mkdir(parents=True);v=r/'verification';v.mkdir()
  for n in ('SPURV-0084.pdf','report.json','corpus-passport.json'):shutil.copyfile(prior/n,f/n)
  for src,n in ((step,'SPURV-0084.step'),(req,'requirements.json')):shutil.copyfile(src,f/n)
  for n in ['0084-roughness-accepted.pdf']+[x[0] for x in old.PROOFS.values()]:shutil.copyfile(root/'verification'/n,v/n)
  op=read(f/'corpus-passport.json');oe={**expected,'pdf_sha256':PREVIOUS};need(old.validate(r,f,f/'SPURV-0084.step',f/'SPURV-0084.pdf',f/'requirements.json',op,oe)==op,'prior exact glyph chain invalid')
 report=folder/'report.json';need(sha(report)==REPORT,'wrong exact current report');a=read(report);g=a['datum_orientation_correction']
 need(a['design_release'] is False and len(a['mutations_rejected'])==41 and a['reproducibility']['pdf_byte_identical'] is True and a['sha256']=={'SPURV-0084.step':old.STEP,'SPURV-0084.pdf':FINAL,'requirements.json':old.RAW},'wrong current report bindings or count')
 need(g['supersedes_pdf_sha256']==PREVIOUS and g['exact_previous_source_replay'] is True and g['manufacturing_release_allowed'] is False,'wrong current proof scope')
 for key,(n,h) in PROOFS.items():
  need(sha(vp/n)==h,'wrong exact proof '+n)
  if key.endswith('_sha256'):need(g[key]==h,'report proof binding mismatch '+key)
 loc=read(vp/PROOFS['physical_locality_report_sha256'][0]);w=loc['witness'];need(loc['old_pdf_sha256']==PREVIOUS and loc['new_pdf_sha256']==FINAL and loc['one_vector_path_changed'] and loc['all_text_unchanged'] and set(loc['raster'])=={'300','600'} and all(x['changed_pixels']>0 and x['outside_approved_box']==0 for x in loc['raster'].values()) and w['datum']=='А' and w['base_support_mm']==[[509.3,143],[512.7,143]] and w['apex_mm']==[511,146.1] and w['physical_ink_stations']==8,'physical planar datum witness mismatch')
 sem=read(vp/PROOFS['annotation_semantic_compare_sha256'][0]);need(sem['before']==PREVIOUS and sem['after']==FINAL and sem['objects_changed']==['datum_A'] and sem['new_datum_triangle_vertices_mm']==[[509.3,143],[512.7,143],[511,146.1]] and all(sem[k] is True for k in ('all_other_objects_exact','all_ocr_spans_and_crops_exact','all_arrow_records_exact','all_yolo_rows_exact','exact_regeneration')) and sem['annotation_negative_count']==12,'exact annotation semantics mismatch')
 neg=read(vp/PROOFS['annotation_negatives_sha256'][0]);need(neg['source_pdf_sha256']==FINAL and len(neg['negative_mutations'])==12 and neg['manufacturing_release_allowed'] is False and neg['model_training_run'] is False,'annotation negative proof mismatch')
 t=read(vp/PROOFS['registry_transition'][0]);need(t['before']['pdf_sha256']==PREVIOUS and t['before']['requirements_sha256']==PRIOR_PASSPORT and t['after']['pdf_sha256']==FINAL and t['after']['requirements_sha256']==PASSPORT and t['after']['cad_sha256']==t['before']['cad_sha256']==old.STEP and t['raw_requirements_sha256']==old.RAW,'registry transition binding mismatch')
 q=read(vp/PROOFS['training_transition'][0]);need(q['before']['source_pdf_sha256']==PREVIOUS and q['after']['source_pdf_sha256']==FINAL and q['after']['bundle_path']=='verification/annotation-datum-0084/0084' and q['after']['counts']==q['before']['counts']==neg['counts'] and q['after']['counts']['objects']==74 and q['after']['counts']['arrows']==52 and q['after']['counts']['ocr_spans']==80 and q['after']['counts']['yolo_rows']==126,'annotation transition binding mismatch')
 return {**expected,'supersedes_pdf_sha256':PREVIOUS,'visual_readability_review':old.REVIEW}
