"""Actual fixed educational pair dispatcher for 0334–0353. No generic generator/release."""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile,re,subprocess
sys.dont_write_bytecode=True
from fifth_wave_routes import PROFILES,SHARED_HELPERS,PENDING
from fifth_wave_inventory_guard import validate_leaf,validate_external,source_map,install_bound_imports,verify_imports,need
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(root,profile,given_step,given_pdf,given_passport):
 root=Path(root).resolve()
 need(profile in PROFILES,'unknown fixed profile')
 meta=PROFILES[profile];sid=meta['sid'];need(meta['status']=='FINAL_AUTHOR_ARCHIVE' and sid not in PENDING,'author final/correction missing: '+sid)
 leaf=root/'examples'/('hlr-'+sid);step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json'
 need([x.resolve() for x in (given_step,given_pdf,given_passport)]==[step,pdf,passport],'exact fixed profile received another set')
 leaf_guard=validate_leaf(root,leaf,meta);external_guard=validate_external(root,meta)
 p=json.loads(passport.read_text());r=json.loads(req.read_text());report=json.loads((leaf/'report.json').read_text())
 need(p==meta['passport'] and p['manufacturing_release_allowed'] is r['manufacturing_release_allowed'] is report['manufacturing_release_allowed'] is False,'source/authority mismatch')
 need(r['designation']==p['designation'] and r['revision']==p['revision'],'structured raw authority mismatch')
 need(sha(leaf/'report.json')==meta['report_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'source hash mismatch')
 mapping=source_map(root,leaf,meta,SHARED_HELPERS);install_bound_imports(mapping)
 sys.path[:0]=[str(leaf),str(root/'scripts')]
 import check,drawing
 need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
 extra={};linked=meta['linked_sha256'];need(linked==p.get('linked_sha256',{}),'linked authority')
 for n,h in linked.items():need(sha(leaf/n)==h,'linked exact hash')
 group=meta['dispatch']
 if group=='MODEL_PDF_TRI_LOCAL':
  need(sid in ('0334','0340','0341','0351'),'dispatch identity');s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs)
  from glyph_audit import review_layer_pair
  v=review_layer_pair(pdf,pdf);need(not v['overlap_cases'],'actual glyph overlap');extra['glyph']={pdf.name:v}
 elif group=='MODEL_PDF_TRI_GLYPH':
  need(sid in ('0335','0336','0337','0343','0344','0347','0350','0352'),'dispatch identity')
  s,gs,geo=check.check_model(step)
  e=check.check_pdf(pdf,s,gs,True,step) if sid=='0336' else check.check_pdf(pdf,s,gs,True)
  if sid in ('0343','0352'):
   import supplemental
   extra['actual_local_roughness_crops']=supplemental.rough_crops(pdf,s)
  if sid in ('0344','0347'):
   import supplemental
   extra['actual_center_crosses']=supplemental.center_crosses(pdf)
  from pdf_glyph_collision_screen import review
  v=review(pdf);need(v['state']=='NO_SELECTED_INK_OVERLAP' and not v['findings'],'actual glyph overlap');extra['glyph']={pdf.name:v}
 elif group=='ACTUAL_VERIFY':
  need(sid in ('0338','0339','0342','0345','0349','0353'),'dispatch identity')
  s,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs,heavy=True,contours=True)
  from glyph_audit import review_layer_pair
  v=review_layer_pair(pdf,pdf);need(not v['overlap_cases'],'actual glyph overlap');extra['glyph']={pdf.name:v}
  import addressed_arrow_audit
  extra['addressed_arrow_roles']=addressed_arrow_audit.run(pdf)
  if sid in ('0338','0345'):
   import cut_arrow_check
   extra['actual_cut_arrow_correction']=cut_arrow_check.verify_current(pdf)
  if sid=='0339':
   import tier_gap
   extra['actual_tier_gap']=tier_gap.verify(pdf)
 elif group=='ASSEMBLY_LINKED':
  need(sid=='0346','assembly dispatch identity')
  a,d,geo=check.check_model(step);e=check.check_pdf(pdf,a,d,geo)
  extra['specification']=check.check_spec(leaf/'specification.pdf');extra['actual_spec_row_glyph_masks']=check.spec_physical(leaf/'specification.pdf',leaf/'specification.pdf')
  check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True)
  from pdf_glyph_collision_screen import review
  extra['glyph']={}
  for q in (pdf,leaf/'specification.pdf'):
   v=review(q);need(v['state']=='NO_SELECTED_INK_OVERLAP' and not v['findings'],'actual glyph overlap '+q.name);extra['glyph'][q.name]=v
 elif group=='ASSEMBLY_TWO_STATIC_STATES':
  need(sid=='0348','two-state assembly dispatch identity')
  alt=leaf/'alternate-B.step';need(sha(alt)==linked['alternate-B.step'],'alternate state identity')
  d,e0,gs,geo=check.check_model(step,alt);e=check.check_pdf(pdf,d,e0,gs)
  extra['specification']=check.check_spec(leaf/'specification.pdf',leaf/'specification.csv',leaf/'occurrences.csv')
  from glyph_audit import review_layer_pair
  extra['glyph']={}
  for q in (pdf,leaf/'specification.pdf'):
   v=review_layer_pair(q,q);need(not v['overlap_cases'],'actual glyph overlap '+q.name);extra['glyph'][q.name]=v
  extra['alternate_state_sha256']=sha(alt);extra['two_static_states_not_motion']=True
 else:raise ValueError('pending/unknown profile-specific dispatch '+sid)
 geo.pop('actual_views',None)
 if sid in ('0334','0348','0351'):
  from pdf_paper_line_width_screen import screen
  stored=json.loads((leaf/'paper-width-screen.json').read_text());stored=stored if isinstance(stored,list) else [stored]
  actual=[screen(q) for q in ([pdf,leaf/'specification.pdf'] if sid=='0348' else [pdf])]
  need(json.loads(json.dumps(actual))==stored and all(x['candidate_paths_below']==0 for report in actual for x in report['pages']),'exact current terminal paper-width replay')
  extra['terminal_current_paper_width']=actual
 # Independent selected physical Form2 gate for the actual separate specification.
 if linked:
  need(set(linked)==({'specification.pdf','specification.csv','occurrences.csv','alternate-B.step'} if sid=='0348' else {'specification.pdf','specification.csv','occurrences.csv'}),'unexpected assembly linked role')
  import fitz
  from shared_spec_form2 import check_form2
  with fitz.open(leaf/'specification.pdf') as doc:extra['form2_shared']={'document_designation':r['designation'],'evidence':check_form2(doc[0],r['designation'],r['name']+' Спецификация')}
 # Exact PDF replay from source; assembly also independently regenerates STEP in a fresh exporter process.
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);q=x/'repeat.pdf'
  if sid=='0348':drawing.render(step,leaf/'alternate-B.step',q)
  else:drawing.render(step,q)
  need(sha(q)==sha(pdf),'exact PDF replay failed')
  if sid=='0346':
   fresh=x/'fresh.step';subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(fresh)],cwd=leaf,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   norm=lambda f:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",f.read_bytes(),count=1)
   need(norm(step)==norm(fresh),'fresh normalized assembly STEP exact replay')
   _,_,gg=check.check_model(fresh);need(gg['actual_occurrence_addresses']==geo['actual_occurrence_addresses'],'fresh XCAF identity')
   rp=x/'fresh.pdf';drawing.render(fresh,rp);need(sha(rp)==sha(pdf),'fresh independent PDF exact')
   extra['fresh_normalized_STEP_exact']=True;extra['exact_XCAF_addresses_and_transforms']=True
  if linked:
   for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:
    q=x/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
 from pdf_form1_aux_gate import review
 full=r.get('drawing_designation',p.get('drawing_designation',p['designation']))
 need(full in (p['designation'],p['designation']+' СБ'),'full designation authority')
 aux=review(pdf,full,required=True,field26_width_mode=meta['field26_width_mode']);need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
 extra['source_inventory_guard']=leaf_guard;extra['external_verification_guard']=external_guard;extra['shared_helper_guard']=verify_imports(root,leaf,mapping,sys.modules)
 return {'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'fifth_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':bool(linked),'linked_sha256':linked,'historical_report_sha256':sha(leaf/'report.json'),'historical_report_negative_count':meta['negative_count_observed'],'additional_physical_negative_counts':meta['additional_physical_negative_counts'],'manufacturing_release_allowed':False},'manufacturing_release_allowed':False}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
 print(json.dumps(run(R,args.profile,args.step,args.pdf,args.passport),ensure_ascii=False,allow_nan=False))
