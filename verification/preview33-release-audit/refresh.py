"""Poststrict selected diagnostic screens. Read-only source; explicit separate output folder.
No CAD, no PDF rewriting, no normative or manufacturing release claim.
"""
from pathlib import Path
import argparse,collections,hashlib,importlib.util,json,sys

def need(ok,msg):
 if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):
 need(not p.exists(),'output exists; use a new folder '+str(p));p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def counts(rows,key):return dict(collections.Counter(q[key] for q in rows))
def main(root,report,out):
 root=root.resolve();report=report.resolve();out=out.resolve();need(root.is_dir(),'source root missing');need(out!=root and not out.is_relative_to(root),'output must be separate from exact source tree');need(not out.exists(),'fresh output folder required');sys.dont_write_bytecode=True;sys.path.insert(0,str(root/'scripts'))
 import release_status as rs
 from pdf_label_font_ratio import audit
 from pdf_text_normcheck import inspect
 from corpus_coverage import PROFILE_CATEGORIES
 reg=root/'examples/corpus-v1.json';s=rs.registry_snapshot(root,reg);r=read(report);v=rs.check_report(report,s,root);need(len(s['rows'])==358 and v['verified_training_sheets']==358 and v['parallel_snapshot_current'] and r['normative_screen_flag_count']==0 and not r['cross_worker_duplicate_ids'],'strict358 not proven')
 by={x['id']:x for x in r['sheets']};need(set(by)==set(s['rows']) and all(q['status']=='passed' for q in by.values()),'blocked or missing strict record')
 # Fresh exact source data, physical witness classification, no hand-carried counts.
 font=[];text=[];tables=[]
 for sid,row in s['rows'].items():
  q=root/row['pdf'];need(sha(q)==row['pdf_sha256'],'current PDF stale '+sid)
  w=audit(q);f=inspect(q);need(isinstance(w,list) and isinstance(f,list),'screen schema '+sid)
  font.append({'id':sid,'pdf_sha256':row['pdf_sha256'],'witnesses':w});text.append({'id':sid,'pdf_sha256':row['pdf_sha256'],'findings':f})
  # Only actual full physical witness can classify a table reference. Not a
  # regex/exemption by label text, and never infer missing headings or rules.
  tw=[z for z in w if z['classification']=='confirmed_table_reference_not_image_label']
  for z in tw:
   b=z['table_reference_witness'];need(isinstance(b,dict) and b.get('classification')==z['classification'] and b.get('matching_heading_bbox_mm') and b.get('rendered_rule_samples',0)>0,'incomplete actual table witness '+sid)
  if tw:tables.append({'id':sid,'pdf_sha256':row['pdf_sha256'],'witnesses':tw})
  need(sha(q)==row['pdf_sha256'],'PDF mutated during read '+sid)
 fontout={'scope':'fresh selected embedded metrics and raster screen on all current exact PDFs; unknown/review retained; no complete normative review','sheets':font,'counts':counts([z for q in font for z in q['witnesses']],'classification')}
 textout={'scope':'fresh selected text screen only; flags need context and geometry review; no manufacturing approval','sheets':text,'counts':counts([z for q in text for z in q['findings']],'code')}
 tableout={'scope':'fresh selected confirmed physical table references from actual font witness classifications, not image-label fonts','sheets':tables,'total':sum(len(q['witnesses'])for q in tables),'manufacturing_release_allowed':False}
 # Independent agreement with strict selected text screening; don't silently
 # publish a contradictory selected-text report even when strict was claimed.
 need(all(q['findings']==by[q['id']]['normative_screen']['findings'] for q in text),'fresh text inspection differs from exact strict report; manual review required')
 # Use the exact historical-compatible current auxiliary diagnostic script,
 # preserve its raw observed vectors/text, add bounded fresh strict witnesses.
 aux_script=root/'verification/preview29/screen_form1_auxiliary.py';sp=importlib.util.spec_from_file_location('current_aux_diagnostic',aux_script);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);aux=mod.scan(root);need(aux['registered']==358 and aux['manifest_sha256']==s['registry_sha256'],'auxiliary registry mismatch')
 for q in aux['sheets']:
  sid=q['id'];row=s['rows'][sid];detail=s['details'][sid];raw=detail['profile_requirements'];passport=detail['requirements'];need(row['pdf_sha256']==q['pdf_sha256'],'aux source mismatch '+sid)
  declarations=[v for v in (raw.get('drawing_designation'),passport.get('drawing_designation')) if v is not None];need(all(isinstance(z,str) and z.startswith(sid)for z in declarations),'invalid explicit designation '+sid)
  # Never manufacture the assembly СБ designation from a file name or from a
  # registry identifier. Retain the actual observed field text as-is.
  assembly=(PROFILE_CATEGORIES.get(row['profile'])=='assemblies' or isinstance(raw.get('assembly'),dict) or bool(passport.get('specification_sha256')) or 'specification.pdf' in passport.get('linked_sha256',{}) or q['field2_actual'].endswith('СБ'))
  if declarations and len(set(declarations))!=1:
   q['field2_identity_status']='REVIEW_CONFLICTING_EXPLICIT_AUTHORITY';q['field26_status']='REVIEW_CONFLICTING_EXPLICIT_AUTHORITY';q['designation_authority']=None;q['authority_source']='conflicting explicit raw/passport drawing_designation; no inferred authority'
  elif assembly and not declarations:
   q['designation_authority']=None;q['authority_source']='assembly candidate; registry id is not independent full drawing designation authority';q['field2_identity_status']='REVIEW_IDENTITY'
   if q['field26_status']=='MATCHED_TEXT_AND_ORIENTATION_ONLY':q['field26_status']='REVIEW_ASSEMBLY_AUTHORITY'
  # A separate bounded strict receipt may confirm actual graphs 19–26. It
  # cannot change unknown authority or promote an unrelated diagnostic result.
  evidence=by[sid].get('evidence',{});inner=evidence.get('evidence',{});phys=inner.get('auxiliary_gate',evidence.get('auxiliary_gate')) if isinstance(inner,dict) else None
  if isinstance(phys,dict) and phys.get('status')=='CHECKED_SELECTED_GRAPH19_26':
   need(phys['pdf_sha256']==q['pdf_sha256'] and phys['manufacturing_release_allowed'] is False and phys['complete_normative_review'] is False,'stale/invalid strict auxiliary receipt '+sid)
   q['strict_selected_physical_auxiliary']={'status':phys['status'],'pdf_sha256':phys['pdf_sha256'],'full_designation':phys['full_designation'],'field26_width_mode':phys['field26_width_mode'],'register_cells':phys['register_cells'],'register_gap_mm':phys['register_gap_mm'],'ink_glyph_witnesses':phys['ink_glyph_witnesses'],'ink_line_witnesses':phys['ink_line_witnesses'],'strict_report_sha256':sha_report,'scope':phys['scope']}
   # Explicit disagreement needs review, even with a receipt; do not overwrite
   # observed field2 or field26 status on the strength of source metadata alone.
   if declarations and len(set(declarations))==1 and phys['full_designation']!=declarations[0]:q['field2_identity_status']='REVIEW_STRICT_SOURCE_DISAGREEMENT';q['field26_status']='REVIEW_STRICT_SOURCE_DISAGREEMENT'
 aux['scope']='fresh source-bound preliminary selected auxiliary vector/text recognition; separately retained exact current strict physical per-leaf receipts only; assembly authority not inferred; no full normcontrol'
 aux['auxiliary_counts']=counts(aux['sheets'],'auxiliary');aux['field26_counts']=counts(aux['sheets'],'field26_status');aux['field2_counts']=counts(aux['sheets'],'field2_identity_status')
 # Preserve prior top-level schemas; metadata/provenance separate. 
 need(len(font)==len(text)==len(aux['sheets'])==358 and len({q['id']for q in font})==358,'incomplete screen inventory')
 need(sha(report)==sha_report and rs.registry_snapshot(root,reg)['registry_sha256']==s['registry_sha256'] and rs.parallel_snapshot(root,s['rows'])==snapshot,'source snapshot/report changed during diagnostics')
 out.mkdir(parents=True)
 outputs={'font-label-current.json':fontout,'text-normcheck-current.json':textout,'table-reference-screen-current.json':tableout,'form1-auxiliary-diagnostic-current.json':aux}
 for n,body in outputs.items():write(out/n,body)
 receipt={'scope':'fresh diagnostic evidence only; all 358 PDFs current exact; no CAD/production or complete normative review','registry_sha256':s['registry_sha256'],'strict_report_sha256':sha_report,'source_snapshot_sha256':r['source_snapshot_sha256'],'script_sha256':{str(p.relative_to(root)):sha(p)for p in [root/'scripts/pdf_label_font_ratio.py',root/'scripts/pdf_text_normcheck.py',root/'scripts/pdf_table_reference_witness.py',aux_script]},'outputs_sha256':{n:sha(out/n)for n in outputs},'font_counts':fontout['counts'],'text_counts':textout['counts'],'table_reference_count':tableout['total'],'auxiliary_counts':aux['auxiliary_counts'],'field26_counts':aux['field26_counts'],'field2_counts':aux['field2_counts'],'strict_physical_auxiliary_receipts':sum('strict_selected_physical_auxiliary'in q for q in aux['sheets']),'manufacturing_release_allowed':False,'complete_normative_review':False};write(out/'diagnostic-refresh-proof.json',receipt);print(json.dumps(receipt,ensure_ascii=False,indent=2))

if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--root',required=True,type=Path);a.add_argument('--strict-report',required=True,type=Path);a.add_argument('--out',required=True,type=Path);p=a.parse_args();sha_report=sha(p.strict_report);sys.path.insert(0,str(p.root.resolve()/'scripts'));sys.dont_write_bytecode=True;import release_status as rs;s0=rs.registry_snapshot(p.root.resolve(),p.root.resolve()/'examples/corpus-v1.json');snapshot=rs.parallel_snapshot(p.root.resolve(),s0['rows']);main(p.root,p.strict_report,p.out)
