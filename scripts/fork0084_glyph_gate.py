"""One exact 0084 correction chain. Never general passport/schema relaxation."""
from pathlib import Path
import hashlib,json
PREDECESSOR='5d7296c0bddcfad5e9a4a18396178cd64949e83ba1ee0b10c85ac73922396f01'
FINAL='453e570c0ec48b69f6628519f0b5efe23aff2805d357093b58ee7e796fa44b1f'
STEP='ab2227b6aa8eb4776b1b97b820ff1db0b44a39b51e76e63310f8c713fe897d33'
RAW='85a5a1c2215bccf19679cef2f91eed5e7258d776dd488a9d82aecfc409474320'
REPORT='842e1cb787a8c2a7a5cc6093931a2d46b3659cef81c7d11ac058cd7017d691a9'
REVIEW='selected flat vector 80 text runs 0 intersections, local correction, not normative certification'
PROOFS={
 'physical_locality_report_sha256':('0084-glyph-physical-locality.json','a0f5f86999d5959b2b8b82d4f4a3f20c25bc93102c863220e703efb4727b48d9'),
 'annotation_semantic_compare_sha256':('0084-glyph-annotation-semantic-compare.json','c078d24b9635006c5f3b4a1026eb814d599ce66e4e37a20c9e038a7127bd863a'),
 'annotation_negative_report_sha256':('0084-glyph-annotation-negatives.json','aa0184cf4c323366c0959523fa8ceb31d9f2f9162d087da178e86d379bb7df26'),
 'paper_width_screen_sha256':('0084-glyph-line-width-screen.json','be9d56583eabb5971bbe06fd457c66aa990d683afca0f22031f8369ca309c4dc'),
 'text_normcheck_sha256':('0084-glyph-text-normcheck.json','37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570'),
 'previous_roughness_replay_sha256':('0084-roughness-replay-current-source.json','5dbaabd5ad54d1a36ff4346f4a3631b88f825050f31f7e1e277afddeffd841c9'),
}
def need(v,detail):
 if not v:raise ValueError('0084 exact glyph correction: '+detail)
def sha(p):
 p=Path(p);need(p.is_file() and not p.is_symlink(),'missing or linked proof '+str(p.name));return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def validate(root,folder,step,pdf,req,p,expected):
 root=Path(root).resolve();folder=Path(folder).resolve();need(folder==root/'examples/hlr-0084','wrong fixed folder')
 need(p.get('designation')=='СПУРВ.0084' and p.get('profile')=='asymmetric_bore_fork_support','wrong fixed identity')
 need(p.get('supersedes_pdf_sha256')==PREDECESSOR and p.get('visual_readability_review')==REVIEW,'wrong predecessor or scope')
 need(sha(step)==STEP and sha(pdf)==FINAL and sha(req)==RAW,'fixed source STEP/PDF/requirements differs')
 v=root/'verification';need(sha(v/'0084-roughness-accepted.pdf')==PREDECESSOR,'wrong predecessor source PDF')
 report=folder/'report.json';need(sha(report)==REPORT,'wrong exact current report');a=read(report);g=a['glyph_correction']
 need(a['design_release'] is False and len(a['mutations_rejected'])==39 and a['reproducibility']['pdf_byte_identical'] is True and a['sha256']=={'SPURV-0084.step':STEP,'SPURV-0084.pdf':FINAL,'requirements.json':RAW},'wrong current report bindings or count')
 need(g['supersedes_pdf_sha256']==PREDECESSOR and g['annotation_replay_byte_identical'] is True and g['all_four_Ra_physical_regions_exact'] is True and g['whole_page_80_glyph_runs_zero_intersection'] is True and g['manufacturing_release_allowed'] is False,'wrong current proof scope')
 for key,(n,h) in PROOFS.items():need(g[key]==h and sha(v/n)==h,'wrong exact proof '+n)
 loc=read(v/PROOFS['physical_locality_report_sha256'][0]);gl=loc['glyph_after'];need(loc['old_pdf_sha256']==PREDECESSOR and loc['new_pdf_sha256']==FINAL and loc['old_replay_exact'] is True and loc['nonlocal_pixel_differences']==0 and len(loc['unchanged_roughness_regions_600dpi'])==4 and gl['pdf_sha256']==FINAL and gl['all_text_runs']==80 and not gl['findings'] and gl['state']=='NO_SELECTED_INK_OVERLAP','wrong physical locality or glyph evidence')
 sem=read(v/PROOFS['annotation_semantic_compare_sha256'][0]);counts=sem['counts'];need(sem['source_pdf_old']==PREDECESSOR and sem['source_pdf_new']==FINAL and sem['step_requirements_same'] and sem['all_52_arrow_geometry_and_address_records_identical'] and sem['all_nominals_requirements_and_addresses_unchanged'] and sem['all_Ra_objects_and_ocr_crops_identical'] and sem['arrow_pdf_seqno_only_changed'] and counts['objects']==74 and counts['ocr_spans']==80 and counts['ocr_eligible']==80 and counts['arrows']==52 and counts['yolo_rows']==126,'wrong annotation semantic proof')
 neg=read(v/PROOFS['annotation_negative_report_sha256'][0]);need(neg['source_pdf_sha256']==FINAL and len(neg['negative_mutations'])==11 and neg['manufacturing_release_allowed'] is False and neg['model_training_run'] is False,'wrong annotation negative proof')
 return {**expected,'supersedes_pdf_sha256':PREDECESSOR,'visual_readability_review':REVIEW}
