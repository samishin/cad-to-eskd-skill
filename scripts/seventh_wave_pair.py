"""Exact fixed author-pair dispatch. Candidate only until actual common strict."""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile,re,subprocess,os,shutil
sys.dont_write_bytecode=True
from seventh_wave_routes import PROFILES,SHARED_HELPERS
from seventh_wave_inventory_guard import validate_leaf,validate_external,source_map,install_bound_imports,verify_imports,need
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(p):return re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",Path(p).read_bytes(),count=1)
def read(p):return json.loads(Path(p).read_text())
def canonical(x):return json.loads(json.dumps(x,ensure_ascii=False))
def run(root,profile,given_step,given_pdf,given_passport):
 need(__debug__,'do not disable author checks')
 root=Path(root).resolve();meta=PROFILES[profile];sid=meta['sid'];need(meta['status']=='AUTHOR_FINAL_STAGED_NOT_COMMON_CHECKED','unexpected staged status')
 leaf=root/'examples'/('hlr-'+sid);step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json';sp=leaf/'specification.pdf'
 need([x.resolve() for x in (given_step,given_pdf,given_passport)]==[step,pdf,passport],'exact fixed profile received another set')
 guard=validate_leaf(root,leaf,meta);external=validate_external(root,meta)
 p=read(passport);r=read(req);report=read(leaf/'report.json')
 need(p==meta['passport'] and p['manufacturing_release_allowed'] is r['manufacturing_release_allowed'] is report['manufacturing_release_allowed'] is False,'source/authority mismatch')
 need(r['designation']==p['designation'] and r['revision']==p['revision'] and r['counts_toward_target'] is False,'structured raw authority mismatch')
 need(sha(passport)==meta['passport_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(leaf/'source-requirements.json')==meta['source_original_sha256'] and sha(leaf/'report.json')==meta['report_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'source hashes mismatch')
 linked=meta['linked_sha256'];expected={'0375':{'specification.pdf','specification.csv','occurrences.csv'},'0377':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv','detail-links.json'},'0382':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv'},'0387':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv','detail-links.json'},'0392':{'P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv'}}.get(sid,set())
 need(linked==p.get('linked_sha256',{}) and set(linked)==expected,'linked authority roles')
 for n,h in linked.items():need(sha(leaf/n)==h,'exact linked hash '+n)
 mapping=source_map(root,leaf,meta,SHARED_HELPERS);install_bound_imports(mapping);sys.path[:0]=[str(leaf),str(root/'scripts')]
 import check,drawing
 need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
 extra={};g=meta['dispatch'];partsteps=[];partpdfs=[]
 if g=='SINGLE':
  need(sid in ('0374','0376','0378','0380','0384','0386','0388'),'wrong dispatch');s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs)
  from glyph_audit import review_layer_pair
  v=review_layer_pair(pdf,pdf);need(not v['overlap_cases'],'fresh glyph overlap');extra['glyph']={pdf.name:v}
  need(canonical(geo)==report['cad'] and canonical(e)==report['pdf'],'fresh actual independent CAD/PDF receipts differ')
  from pdf_paper_line_width_screen import screen
  width=screen(pdf);need(all(q['candidate_paths_below']==0 for q in width['pages']),'author paper width');extra['paper_width']=width
 elif g=='MODEL4_SINGLE':
  need(sid in ('0381','0383','0385','0389','0390','0391','0393'),'wrong dispatch');need(p['source_semantic_review_required'] is report['source_semantic_review_required'] is False,'no source semantic blocker')
  s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs,geo,physical=True)
  need(canonical(geo)==report['geometry'] and canonical(e)==report['pdf'],'fresh actual CAD/PDF receipts differ')
  from pdf_glyph_collision_screen import review as glyph_review
  z=glyph_review(pdf);need(not z['findings'],'fresh author glyph overlap');extra['glyph']={pdf.name:z}
 elif g=='SEMANTIC_SINGLE':
  need(sid=='0379','wrong dispatch');cl=read(leaf/'semantic-closure.json')
  need(cl['status']=='CLOSED_EDUCATIONAL_ONLY' and p['source_semantic_review_required'] is report['source_semantic_review_required'] is False and cl['manufacturing_release_allowed'] is False,'explicit limited semantic closure')
  need(cl['source_sha256']==sha(leaf/'source-requirements.json') and cl['actual_sha256']==sha(req) and cl['actual_STEP_sha256']==sha(step) and cl['actual_PDF_sha256']==sha(pdf) and cl['actual_report_sha256']==sha(leaf/'report.json') and p['semantic_closure_sha256']==sha(leaf/'semantic-closure.json'),'exact source closure hashes')
  s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs,geo,physical=True)
  need(canonical(geo)==report['geometry'] and canonical(e)==report['pdf'] and geo['source_semantic_review_required'] is False and geo['actual_A_hatch_area']==640.0,'fresh actual boundary section evidence')
  from pdf_glyph_collision_screen import review as glyph_review
  z=glyph_review(pdf);need(not z['findings'],'fresh author glyph overlap');extra['glyph']={pdf.name:z};extra['semantic_closure']=cl
 elif g=='ASSEMBLY_LOCAL_SHARED':
  need(sid in ('0382','0392'),'wrong dispatch');keys=('P1','P2');partsteps=[leaf/(k+'.step') for k in keys];partpdfs=[leaf/(k+'.pdf') for k in keys]
  d,gs,geo=check.check_model(step);e=check.check_pdf(pdf,d,gs);extra['specification']=check.check_spec(sp,leaf/'specification.csv',leaf/'occurrences.csv')
  extra['details']={}
  for i,t,q in zip(range(1,3),partsteps,partpdfs):
   ss,gg=check.check_detail_model(t,d,i);extra['details'][f'P{i}']=check.check_detail_pdf(q,ss,gg,i)
  need(canonical(geo)==report['cad'] and canonical(e)==report['pdf'] and canonical(list(extra['details'].values()))==report['details'] and canonical(extra['specification'])==report['specification'],'fresh exact local assembly receipts')
  inv=geo['actual_XCAF'];leaves={q['occurrence_name_observed']:q for q in inv['occurrences'] if q['kind']=='leaf'}
  if sid=='0382':
   need(inv['root_count']==1 and inv['expanded_leaf_occurrence_count']==3 and inv['unique_leaf_definition_count']==2 and set(leaves)=={'BASE','INSERT_A','INSERT_B'} and leaves['INSERT_A']['definition_label']==leaves['INSERT_B']['definition_label']!=leaves['BASE']['definition_label'],'actual shared P2 definition identity')
   need(leaves['INSERT_A']['address_xcaf']!=leaves['INSERT_B']['address_xcaf'] and r['assembly']['BOM'][1]['quantity']==2,'actual distinct P2 occurrences and source quantity')
  else:
   need(inv['root_count']==1 and inv['expanded_leaf_occurrence_count']==2 and inv['unique_leaf_definition_count']==2 and set(leaves)=={'X_BAR','Y_BAR'} and leaves['X_BAR']['definition_label']!=leaves['Y_BAR']['definition_label'],'actual distinct two crossed bar definitions/occurrences')
   need(geo['actual_volume_interference_zero'] is True and abs(sum(q[-1] for q in geo['contacts'])-880)<1e-5 and [q['quantity'] for q in r['assembly']['BOM']]==[1,1],'actual source contact and quantities')
  from glyph_audit import review_layer_pair
  extra['glyph']={}
  for q in [pdf,sp,*partpdfs]:
   z=review_layer_pair(q,q);need(not z['overlap_cases'],'fresh actual glyph overlap '+q.name);extra['glyph'][q.name]=z
  from pdf_paper_line_width_screen import screen
  widths={q.name:screen(q) for q in [sp,pdf,*partpdfs]}
  need(canonical(widths)==read(leaf/'paper-width-screen.json') and all(z['candidate_paths_below']==0 for p0 in widths.values() for z in p0['pages']),'exact all current paper-width witnesses');extra['paper_width']=widths
  import fitz
  from shared_spec_form2 import check_form2
  with fitz.open(sp) as doc:extra['form2_shared']=check_form2(doc[0],r['designation'],r['name']+' Спецификация')
 elif g in ('ASSEMBLY','ASSEMBLY_DETAILS'):
  need(sid in ('0375','0377','0387'),'wrong dispatch')
  if sid in ('0377','0387'):
   keys=('P1','P2');partsteps=[leaf/(k+'.step') for k in keys];partpdfs=[leaf/(k+'.pdf') for k in keys]
   a,d,gs,geo=check.check_model(step,*partsteps);extra['details']={k:check.check_part_pdf(q,t,k,physical=True) for k,t,q in zip(keys,partsteps,partpdfs)}
   link=check.detail_catalog(step,*partsteps,*partpdfs,geo);need(canonical(link)==read(leaf/'detail-links.json'),'fresh exact detail catalog')
   from detail_link_proof import check_link
   need(check_link(link) is True and p['additional_registry_count']==0 and p['issued_local_detail_document_count']==2,'detail identity/count')
   extra['actual_detail_link']=link
  else:
   a,d,gs,geo=check.check_model(step);need(p['additional_registry_count']==0 and p['unissued_detail_document_count']==3,'unissued details not invented')
  e=check.check_pdf(pdf,d,gs,geo,physical=True);extra['specification']=check.check_spec(sp)
  check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True,step)
  n=check.text_physical(sp,sp,lambda q,t:60<=q['chars'][0][2][1]/check.U<(76 if sid in ('0377','0387') else 84))
  need(n==report['selected_spec_text_masks'],'actual spec row glyph count');extra['selected_spec_text_masks']=n
  from pdf_glyph_collision_screen import review as glyph_review
  extra['glyph']={}
  for q in [pdf,sp,*partpdfs]:
   v=glyph_review(q);need(not v['findings'],'fresh author glyph overlap '+q.name);extra['glyph'][q.name]=v
  need(canonical(geo)==report['geometry'] and canonical(e)==report['pdf'],'fresh actual CAD/PDF receipt mismatch')
  if sid in ('0377','0387'):need(canonical(extra['details'])==report['detail_pdfs'],'fresh actual linked part receipt mismatch')
  if sid=='0375':
   import position_crossing_proof
   with tempfile.TemporaryDirectory() as td0:
    l=Path(td0)/'leaf';shutil.copytree(leaf,l);shutil.copy2(root/'verification/seventh-wave-author-source/0375/historical-pre-position.pdf',l/'pre-position.pdf');orig=position_crossing_proof.ROOT
    try:position_crossing_proof.ROOT=l;loc=position_crossing_proof.prove()
    finally:position_crossing_proof.ROOT=orig
    need(canonical(loc)==read(leaf/'position-correction-proof.json'),'fresh position locality proof');extra['position_correction']=loc
  import fitz
  from shared_spec_form2 import check_form2
  with fitz.open(sp) as doc:extra['form2_shared']=check_form2(doc[0],r['designation'],r['name']+' Спецификация')
 else:raise ValueError('unknown author dispatch '+sid)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);q=x/'repeat.pdf';drawing.render(step,q);need(sha(q)==sha(pdf),'exact archive PDF replay')
  if sid in ('0380','0386','0388'):
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'address_trap_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=180)
   q0=read(x0/'address-trap-proof.json');old0=read(leaf/'address-trap-proof.json')
   need(q0['step_sha256']==old0['step_sha256']==sha(step) and set(q0['cases'])==set(old0['cases']),'supplemental address proof binding')
   for k,v in q0['cases'].items():
    need(v['actual_valid_STEP'] is True and abs(v['volume_delta_mm3'])<1e-5 and v['actual_changed_address_probes']==old0['cases'][k]['actual_changed_address_probes'],'fresh actual equal-volume address witness '+k)
   extra['actual_supplemental_address_traps']=q0
  if sid=='0384':
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'address_trap_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=180)
   q0=read(x0/'address-trap-proof.json');old0=read(leaf/'address-trap-proof.json')
   need(q0['step_sha256']==old0['step_sha256']==sha(step) and set(q0['cases'])==set(old0['cases']),'supplemental address proof binding')
   for k,v in q0['cases'].items():
    need(v['actual_valid_STEP'] is True and abs(v['volume_delta_mm3']-old0['cases'][k]['volume_delta_mm3'])<1e-5 and v['actual_changed_address_probes']==old0['cases'][k]['actual_changed_address_probes'],'fresh actual independently predicted address witness '+k)
   extra['actual_supplemental_address_traps']=q0
  if sid=='0387':
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'supplemental_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=240)
   q0=read(x0/'supplemental-proof.json');old0=read(leaf/'supplemental-proof.json')
   need(p['supplemental_proof_sha256']==sha(leaf/'supplemental-proof.json'),'exact historical supplemental binding')
   for k in ('seam_gap','seam_overlap'):
    need(q0[k]['rejected'] is True and all(abs(q0[k][j]-old0[k][j])<1e-5 for j in ('overlap_mm3','contact_surface_area_sum_mm2','distance_mm')),'fresh actual independent seam mutation '+k)
   need(q0['old_position1']==old0['old_position1'] and q0['old_position1']['negative_rejected'] is True,'fresh old leader collision')
   extra['actual_supplemental_seam_and_position']=q0
  if sid=='0385':
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'mark_clearance_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=180)
   q0=read(x0/'mark-clearance-proof.json');need(q0==read(leaf/'mark-clearance-proof.json') and p['mark_clearance_proof_sha256']==sha(leaf/'mark-clearance-proof.json') and q0['corrected']=={'BV_stem_overlap_mm':[0.,0.],'A_tick_axis_overlap_mm':0.},'fresh exact actual selected mark clearance')
   extra['actual_mark_clearance']=q0
  if sid in ('0379','0381','0383','0385','0389','0390','0391','0393'):
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(x/'fresh.step')],cwd=leaf,env=env,check=True)
   need(norm(step)==norm(x/'fresh.step'),'fresh normalized STEP exact');gg=check.check_model(x/'fresh.step')[2];need(canonical(gg)==canonical(geo),'fresh exact closure geometry');drawing.render(x/'fresh.step',x/'fresh.pdf');need(sha(x/'fresh.pdf')==sha(pdf),'fresh exact PDF');extra['fresh_normalized_STEP_exact']=True
  if sid=='0393':
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'projection_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=240)
   q0=read(x0/'projection-proof.json');need(q0==read(leaf/'projection-proof.json') and p['projection_proof_sha256']==sha(leaf/'projection-proof.json'),'fresh exact actual circle projection and glyph proof');extra['actual_projection_proof']=q0
  if sid=='0382':
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'address_trap_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=240)
   q0=read(x0/'address-trap-proof.json');old0=read(leaf/'address-trap-proof.json')
   need(q0['step_sha256']==old0['step_sha256']==sha(step) and set(q0['cases'])==set(old0['cases']),'supplemental exact assembly address proof binding')
   for k,v in q0['cases'].items():
    need(v['actual_valid_STEP'] is True and all(abs(x)<1e-5 for x in v['individual_volume_delta_mm3']) and v['actual_changed_address_probes']==old0['cases'][k]['actual_changed_address_probes'] and any(x['decisive_nonboundary_flip'] for x in v['actual_changed_address_probes']),'fresh actual individual equal-volume address witness '+k)
   extra['actual_supplemental_address_traps']=q0
   for i,k,t in zip(range(1,3),keys,partsteps):
    q=x/(k+'.pdf');drawing.detail_render(t,q,i);need(sha(q)==linked[k+'.pdf'],'exact linked local detail PDF '+k)
   for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:
    q=x/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
  elif sid=='0392':
   x0=x/'supplemental-leaf';shutil.copytree(leaf,x0)
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   subprocess.run([sys.executable,str(x0/'address_dimension_proof.py')],cwd=x0,env=env,check=True,capture_output=True,text=True,timeout=240)
   q0=read(x0/'address-dimension-proof.json');need(q0==read(leaf/'address-dimension-proof.json') and sum(v['actual_extension_segments'] for k,v in q0.items()if k.endswith('.pdf'))==28 and sum(v['actual_ink_samples'] for k,v in q0.items()if k.endswith('.pdf'))==84 and q0['masked_extension_negative'],'fresh actual linked dimensional extension receipt');extra['actual_address_extension_proof']=q0
   for i,k,t in zip(range(1,3),keys,partsteps):
    q=x/(k+'.pdf');drawing.detail_render(t,q,i);need(sha(q)==linked[k+'.pdf'],'exact linked local detail PDF '+k)
   for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:
    q=x/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
  elif linked:
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   cmd='from geometry import make_model; from pathlib import Path; import sys; f=Path(sys.argv[1]);make_model(f/"fresh.step")'
   if sid in ('0377','0387'):cmd+=';from geometry import extract_details;extract_details(f/"fresh.step",f/"P1.step",f/"P2.step")'
   subprocess.run([sys.executable,'-c',cmd,str(x)],cwd=leaf,env=env,check=True)
   need(norm(step)==norm(x/'fresh.step'),'fresh normalized assembly STEP exact')
   if sid in ('0377','0387'):
    for k,t in zip(keys,partsteps):need(norm(t)==norm(x/(k+'.step')),'fresh normalized local step '+k)
    gg=check.check_model(x/'fresh.step',*[x/(k+'.step') for k in keys])[3]
    import detail_drawing
    for k in keys:
     q=x/(k+'.pdf');detail_drawing.render_part(x/(k+'.step'),q,k);need(sha(q)==linked[k+'.pdf'],'fresh exact detail PDF '+k)
   else:gg=check.check_model(x/'fresh.step')[3]
   need(canonical(gg)==canonical(geo),'fresh actual XCAF and geometry replay')
   f=x/'fresh.pdf';drawing.render(x/'fresh.step',f);need(sha(f)==sha(pdf),'fresh exact assembly PDF')
   for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:
    q=x/n;fun(q,x/'fresh.step') if n=='occurrences.csv' else fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
   extra['fresh_normalized_STEP_exact']=True
 from pdf_form1_aux_gate import review
 full=r.get('drawing_designation',p.get('drawing_designation',p['designation']));need(full in (p['designation'],p['designation']+' СБ'),'full designation authority')
 aux=review(pdf,full,required=True,field26_width_mode=meta['field26_width_mode']);need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
 if sid in ('0377','0382','0387','0392'):
  extra['detail_auxiliary']={}
  for k in keys:
   v=review(leaf/f'{k}.pdf',r['definitions'][k]['designation'],required=True,field26_width_mode='digital');need(v['status']=='CHECKED_SELECTED_GRAPH19_26','linked detail aux '+k);extra['detail_auxiliary'][k]=v
 extra['source_inventory_guard']=guard;extra['external_verification_guard']=external;extra['shared_helper_guard']=verify_imports(root,leaf,mapping,sys.modules)
 validate_leaf(root,leaf,meta)
 return {'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'seventh_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':bool(linked),'linked_sha256':linked,'historical_report_sha256':sha(leaf/'report.json'),'historical_report_negative_count':meta['negative_count_observed'],'manufacturing_release_allowed':False},'manufacturing_release_allowed':False}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
 print(json.dumps(run(R,args.profile,args.step,args.pdf,args.passport),ensure_ascii=False,allow_nan=False))
