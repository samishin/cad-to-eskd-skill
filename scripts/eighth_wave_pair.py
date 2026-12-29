"""Fixed authored civilian leaves; successful actual replay is required, not historical report alone."""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile,re,subprocess,os,shutil
sys.dont_write_bytecode=True
from eighth_wave_routes import PROFILES,SHARED_HELPERS
from eighth_wave_inventory_guard import validate_leaf,validate_external,source_map,install_bound_imports,verify_imports,need
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(p):return re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",Path(p).read_bytes(),count=1)
def read(p):return json.loads(Path(p).read_text())
def canonical(x):return json.loads(json.dumps(x,ensure_ascii=False))
def run(root,profile,given_step,given_pdf,given_passport):
 need(__debug__,'do not disable author checks')
 root=Path(root).resolve();meta=PROFILES[profile];sid=meta['sid'];need(meta['status']=='AUTHOR_FINAL_STAGED_NOT_COMMON_CHECKED','unexpected staged status')
 leaf=root/'examples'/('hlr-'+sid);step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json'
 need([x.resolve() for x in (given_step,given_pdf,given_passport)]==[step,pdf,passport],'exact fixed profile received another set')
 guard=validate_leaf(root,leaf,meta);external=validate_external(root,meta);p=read(passport);r=read(req);report=read(leaf/'report.json')
 need(p==meta['passport'] and p['manufacturing_release_allowed'] is r['manufacturing_release_allowed'] is report['manufacturing_release_allowed'] is False,'source/authority mismatch')
 need(r['designation']==p['designation'] and r['revision']==p['revision']=='01' and not p.get('linked_sha256',{}) and not meta['linked_sha256'],'fixed single-part authority')
 need(sha(passport)==meta['passport_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(leaf/'source-requirements.json')==meta['source_original_sha256'] and sha(leaf/'report.json')==meta['report_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'exact source hash mismatch')
 mapping=source_map(root,leaf,meta,SHARED_HELPERS);install_bound_imports(mapping);sys.path[:0]=[str(leaf),str(root/'scripts')]
 import check,drawing
 need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
 extra={};g=meta['dispatch'];s,gs,geo=check.check_model(step)
 if g=='MODEL4_SINGLE':
  need(sid in ('0394','0395','0400','0401','0404','0405','0410','0411','0413'),'wrong dispatch');need(p['source_semantic_review_required'] is report['source_semantic_review_required'] is False,'source semantic blocker')
  if sid=='0413':
   a=read(leaf/'source-requirements.json');a['revision']='01';a['source_transition']=r['source_transition'];need(a==r and r['source_transition']['source_sha256']==meta['source_original_sha256'],'exact source authority revision transition')
  else:need(sha(req)==meta['source_original_sha256'],'raw authority unchanged')
  e=check.check_pdf(pdf,s,gs,geo,physical=True)
  need(canonical(geo)==report['geometry'] and canonical(e)==report['pdf'],'fresh actual CAD/PDF receipts differ')
  from pdf_glyph_collision_screen import review as glyph_review
  z=glyph_review(pdf);need(not z['findings'],'fresh author glyph overlap');extra['glyph']={pdf.name:z}
 elif g=='SINGLE':
  need(sid in ('0396','0397','0398','0399','0402','0403','0406','0407','0408','0409','0412'),'wrong dispatch')
  a=read(leaf/'source-requirements.json')
  need(r['counts_toward_target'] is False and a['geometry']==r['geometry'] and a['unknown_fields']==r['unknown_fields'],'source geometry/unknowns changed')
  if sid=='0412':
   a['revision']='01';a['authority']['status']='authorial_educational_geometry_only';tx=read(leaf/'source-transition.json');need(a==r and tx['source_sha256']==meta['source_original_sha256'] and tx['current_sha256']==meta['raw_requirements_sha256'],'exact source authority revision transition')
  e=check.check_pdf(pdf,s,gs)
  need(canonical(geo)==report['cad'] and canonical(e)==report['pdf'],'fresh actual independent CAD/PDF receipts differ')
  from glyph_audit import review_layer_pair
  v=review_layer_pair(pdf,pdf);need(not v['overlap_cases'],'fresh glyph overlap');extra['glyph']={pdf.name:v}
  need(canonical(v)==report['glyph'],'fresh glyph receipt differs')
 else:raise ValueError('unknown author dispatch '+sid)
 from pdf_paper_line_width_screen import screen
 width=screen(pdf);need(all(q['candidate_paths_below']==0 for q in width['pages']),'author paper width');extra['paper_width']=width
 if meta['paper_width_required']:
  historic=read(leaf/'paper-width-screen.json');historic=historic.get(pdf.name,historic)
  need(canonical(width)==historic,'fresh paper-width receipt differs')
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);q=x/'repeat.pdf';drawing.render(step,q);need(sha(q)==sha(pdf),'exact archive PDF replay')
  env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
  if sid=='0409':
   old=root/'verification/eighth-wave-author-source'/sid/'baseline-0409.pdf';rebuilt=x/'old-closed-chain.pdf';drawing.render(step,rebuilt,'old_closed_chain');need(sha(old)==sha(rebuilt),'old actual closed-chain replay changed')
   try:check.check_pdf(old,s,gs)
   except (AssertionError,ValueError,RuntimeError) as err:need('closed flange dimension chain' in str(err),'old chain rejected for wrong reason');extra['actual_old_closed_chain_rejected']=str(err)
   else:raise ValueError('accepted old actual flange chain')
   for mode in ('missing_overall','missing_shoulder','wrong_flange_width'):
    missing=x/(mode+'.pdf');drawing.render(step,missing,mode)
    try:check.check_pdf(missing,s,gs)
    except (AssertionError,ValueError,RuntimeError) as err:extra['actual_'+mode+'_rejected']=str(err)
    else:raise ValueError('accepted actual dimension mutation '+mode)
  if sid=='0408':
   old=root/'verification/eighth-wave-author-source'/sid/'baseline-0408.pdf';rebuilt=x/'old-closed-chain.pdf';drawing.render(step,rebuilt,'old_closed_chain');need(sha(old)==sha(rebuilt),'old actual closed-chain replay changed')
   try:check.check_pdf(old,s,gs)
   except (AssertionError,ValueError,RuntimeError) as err:need('closed linear dimension chain' in str(err),'old chain rejected for wrong reason');extra['actual_old_closed_chain_rejected']=str(err)
   else:raise ValueError('accepted old actual closed chain')
   missing=x/'missing-controlling-32.pdf';drawing.render(step,missing,'missing_stem_length')
   try:check.check_pdf(missing,s,gs)
   except (AssertionError,ValueError,RuntimeError) as err:extra['actual_missing_controlling_dimension_rejected']=str(err)
   else:raise ValueError('accepted missing actual controlling dimension')

  if g=='MODEL4_SINGLE':
   subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'fresh.step')],cwd=leaf,env=env,check=True)
   need(norm(step)==norm(x/'fresh.step'),'fresh normalized STEP exact')
   gg=check.check_model(x/'fresh.step')[2];need(canonical(gg)==canonical(geo),'fresh exact closure geometry')
   drawing.render(x/'fresh.step',x/'fresh.pdf');need(sha(x/'fresh.pdf')==sha(pdf),'fresh exact closure PDF');extra['fresh_normalized_STEP_exact']=True
   script='tile_proof.py' if sid=='0395' else 'supplemental.py';proof='tile-proof.json' if sid=='0395' else 'supplemental-report.json'
   out=subprocess.run([sys.executable,str(leaf/script)],cwd=leaf,env=env,check=True,capture_output=True,text=True,timeout=240)
   q0=json.loads(out.stdout);need(q0==read(leaf/proof),'fresh targeted physical proof mismatch');extra['supplemental_actual']=q0
   if sid=='0395':
    bad=x/'old-axis.pdf';drawing.render(step,bad,'old_axis_cross')
    try:check.check_pdf(bad,s,gs,geo,False)
    except (AssertionError,ValueError,RuntimeError):extra['old_axis_cross_actual_rejected']=True
    else:raise ValueError('accepted old actual axis crossing')
  if sid in ('0398','0399','0406','0407'):
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   subprocess.run([sys.executable,str(x0/'address_trap_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=480 if sid=='0407' else 240)
   q0=read(x0/'address-trap-proof.json');old0=read(leaf/'address-trap-proof.json')
   need(q0['step_sha256']==old0['step_sha256']==sha(step) and set(q0['cases'])==set(old0['cases']),'supplemental address proof binding')
   for k,v in q0['cases'].items():
    need(v['actual_valid_STEP'] is True and abs(v['volume_delta_mm3'])<1e-5 and v['actual_changed_address_probes']==old0['cases'][k]['actual_changed_address_probes'],'fresh actual equal-volume address witness '+k)
   extra['actual_supplemental_address_traps']=q0
 from pdf_form1_aux_gate import review
 aux=review(pdf,p['designation'],required=True,field26_width_mode=meta['field26_width_mode']);need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
 extra['source_inventory_guard']=guard;extra['external_verification_guard']=external;extra['shared_helper_guard']=verify_imports(root,leaf,mapping,sys.modules)
 validate_leaf(root,leaf,meta)
 return {'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'eighth_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':False,'linked_sha256':{},'historical_report_sha256':sha(leaf/'report.json'),'historical_report_negative_count':meta['negative_count_observed'],'manufacturing_release_allowed':False},'manufacturing_release_allowed':False}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
 print(json.dumps(run(R,args.profile,args.step,args.pdf,args.passport),ensure_ascii=False,allow_nan=False))
