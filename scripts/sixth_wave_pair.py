"""WIP fixed author-pair dispatch, 0354–0365. No common checked count."""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile,re,subprocess,os
sys.dont_write_bytecode=True
from sixth_wave_routes import PROFILES,SHARED_HELPERS
from sixth_wave_inventory_guard import validate_leaf,validate_external,source_map,install_bound_imports,verify_imports,need
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(p):return re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",Path(p).read_bytes(),count=1)
def read(p):return json.loads(Path(p).read_text())
def run(root,profile,given_step,given_pdf,given_passport):
 need(__debug__,'do not disable author checks')
 root=Path(root).resolve();meta=PROFILES[profile];sid=meta['sid'];need(meta['status']=='AUTHOR_FINAL_STAGED_NOT_COMMON_CHECKED','unexpected staged status')
 leaf=root/'examples'/('hlr-'+sid);step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json'
 need([x.resolve() for x in (given_step,given_pdf,given_passport)]==[step,pdf,passport],'exact fixed profile received another set')
 guard=validate_leaf(root,leaf,meta);external=validate_external(root,meta)
 p=read(passport);r=read(req);report=read(leaf/'report.json')
 need(p==meta['passport'] and p['manufacturing_release_allowed'] is r['manufacturing_release_allowed'] is report['manufacturing_release_allowed'] is False,'source/authority mismatch')
 need(r['designation']==p['designation'] and r['revision']==p['revision'],'structured raw authority mismatch')
 need(sha(passport)==meta['passport_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(leaf/'report.json')==meta['report_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'source hashes mismatch')
 linked=meta['linked_sha256'];need(linked==p.get('linked_sha256',{}),'linked authority')
 for n,h in linked.items():need(sha(leaf/n)==h,'exact linked hash '+n)
 mapping=source_map(root,leaf,meta,SHARED_HELPERS);install_bound_imports(mapping);sys.path[:0]=[str(leaf),str(root/'scripts')]
 import check,drawing
 need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
 extra={};g=meta['dispatch'];sp=leaf/'specification.pdf';alt=leaf/'alternate-B.step';geo=None
 if g=='TRI_GLYPH':
  need(sid in ('0354','0355'),'wrong dispatch');s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs,True)
  need(e['glyph_screen']['state']=='NO_SELECTED_INK_OVERLAP' and not e['glyph_screen']['findings'],'fresh author glyph screen')
  if sid=='0354':
   extra['actual_local_width_receipt']=check.tolerance_receipt(r,geo)
   import supplemental
   extra['actual_roughness_crops']=supplemental.rough_crops(pdf,s)
  else:
   import supplemental
   extra['actual_center_crosses']=supplemental.crosses(pdf)
 elif g=='TRI_LOCAL':
  need(sid in ('0356','0358','0360','0362','0364','0366','0368','0370'),'wrong dispatch');s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs)
  from glyph_audit import review_layer_pair
  v=review_layer_pair(pdf,pdf);need(not v['overlap_cases'],'fresh glyph overlap');extra['glyph']={pdf.name:v}
 elif g=='TRI_SCREEN':
  need(sid=='0372','wrong dispatch');s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs,True)
  need(sha(leaf/'center-width-locality.json')==meta['center_width_locality_sha256'] and sha(leaf/'registry-transition.json')==meta['center_width_transition_sha256'],'exact historical center width transition')
  cw=e['a1_centerline_width_receipt'];need(cw['all_50_checked'] is True and len(cw['segments'])==50 and json.loads(json.dumps(cw))==report['pdf']['a1_centerline_width_receipt'],'fresh exact selected A1 centerline receipt')
  extra['actual_center_width_receipt']=cw
  need(e['glyph_screen']['state']=='NO_SELECTED_INK_OVERLAP' and not e['glyph_screen']['findings'],'fresh author glyph screen')
 elif g=='MODEL4':
  need(sid in ('0361','0363','0367','0371'),'wrong dispatch');s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs,geo,physical=True)
  if sid=='0367':
   from outer_plane_witness import proof as actual_plane
   extra['outer_plane_witness']=actual_plane(step);need(json.loads(json.dumps(extra['outer_plane_witness']))==read(leaf/'outer-plane-witness.json'),'fresh exact outer plane witnesses')
  if sid=='0371':
   import leader_crossing_proof,shutil
   with tempfile.TemporaryDirectory() as td0:
    x0=Path(td0)/'leaf';shutil.copytree(leaf,x0);shutil.copy2(root/'verification/sixth-wave-author-source/0371/historical-pre-leader.pdf',x0/'pre-leader.pdf');orig=leader_crossing_proof.ROOT
    try:leader_crossing_proof.ROOT=x0;loc=leader_crossing_proof.prove()
    finally:leader_crossing_proof.ROOT=orig
    need(json.loads(json.dumps(loc))==read(leaf/'leader-correction-proof.json'),'fresh exact leader correction locality');extra['actual_leader_correction']=loc
 elif g=='ASSEMBLY':
  need(sid=='0357','wrong dispatch');a,d,geo=check.check_model(step);e=check.check_pdf(pdf,a,d,geo);extra['specification']=check.check_spec(sp)
  extra['actual_spec_row_glyph_masks']=check.spec_physical(sp,sp);check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True)
 elif g=='ASSEMBLY_TWO':
  need(sid=='0359','wrong dispatch');d,e0,geo,_=check.check_model(step,alt);e=check.check_pdf(pdf,d,e0,geo);extra['specification']=check.check_spec(sp)
  extra['actual_spec_row_glyph_masks']=check.spec_physical(sp,sp);check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True)
  check.check_state_bom(leaf/'state-A-bom.csv',step,'A');check.check_state_bom(leaf/'state-B-bom.csv',alt,'B')
 elif g=='ASSEMBLY_DETAILS':
  need(sid=='0365','wrong dispatch');p1,p2,f1,f2=(leaf/n for n in ('P1.step','P2.step','P1.pdf','P2.pdf'));d,e0,geo,parts=check.check_model(step,alt,p1,p2);e=check.check_pdf(pdf,d,e0,geo)
  dt1=check.check_part_pdf(f1,p1,'P1');dt2=check.check_part_pdf(f2,p2,'P2');spec=check.check_spec(sp)
  spec['actual_row_glyph_masks']=check.text_physical(sp,sp,lambda q,t:60<q['bbox'][1]/check.U<q['bbox'][3]/check.U<84 and t.strip());need(spec['actual_row_glyph_masks']==12,'spec physical selected quantity/text')
  e['actual_position_glyph_masks']=check.text_physical(pdf,pdf,lambda q,t:t in ('1','2') and q['chars'][0][2][1]/check.U<52);need(e['actual_position_glyph_masks']==2,'assembly position physical')
  dt1['actual_dimension_glyph_masks']=check.text_physical(f1,f1,lambda q,t:t in ('140','70','8'));need(dt1['actual_dimension_glyph_masks']==3,'P1 dimension physical')
  dt2['actual_dimension_glyph_masks']=check.text_physical(f2,f2,lambda q,t:t in ('38*','23*','40*','12*','5*','6*'));need(dt2['actual_dimension_glyph_masks']==6,'P2 dimension physical')
  check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True);check.check_state_bom(leaf/'state-A-bom.csv',step,'A');check.check_state_bom(leaf/'state-B-bom.csv',alt,'B')
  link=check.detail_catalog(step,alt,p1,p2,f1,f2,geo);need(link==read(leaf/'detail-links.json'),'actual detail definition linkage')
  from detail_link_proof import check_link
  need(check_link(link) is True,'stored and actual detail link consistency')
  need(all(x['counts_as_additional_registry_sheet'] is False for x in link['rows']) and p['additional_detail_registry_count']==0,'detail count scope')
  extra['details']={'P1':dt1,'P2':dt2,'actual_link':link,'additional_registry_count':0};extra['specification']=spec
 elif g=='ASSEMBLY_THREE_DETAILS':
  need(sid=='0369','wrong dispatch');keys=('P1','P2','P3');partsteps=[leaf/(k+'.step') for k in keys];partpdfs=[leaf/(k+'.pdf') for k in keys];a,d,gs,geo=check.check_model(step,*partsteps);e=check.check_pdf(pdf,d,gs,geo,physical=True)
  from source_transition import check_transition
  check_transition();cl=read(leaf/'source-closure.json');need(p['source_semantic_review_required'] is cl['source_semantic_review_required'] is False and p['source_semantic_review_status']==cl['status']=='CLOSED_AUTHORIAL_SEMANTIC_REVIEW_EDUCATIONAL_ONLY','limited source closure');need(cl['actual_rev02_raw_sha256']==sha(req) and cl['actual_rev02_report_sha256']==sha(leaf/'report.json') and cl['source_transition_proof_sha256']==sha(leaf/'source-transition-proof.json') and cl['revision_locality_proof_sha256']==sha(leaf/'revision-locality-proof.json'),'closure exact bindings')
  extra['details']={k:check.check_part_pdf(q,t,k,physical=True) for k,t,q in zip(keys,partsteps,partpdfs)};extra['specification']=check.check_spec(sp);check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True)
  extra['specification']['selected_actual_text_masks']=check.text_physical(sp,sp,lambda q,t:60<=q['chars'][0][2][1]/check.U<84);need(extra['specification']['selected_actual_text_masks']==18,'actual spec text masks')
  link=check.detail_catalog(step,*partsteps,*partpdfs,geo);need(json.loads(json.dumps(link))==read(leaf/'detail-links.json'),'actual exact catalog');from detail_link_proof import check_link
  need(check_link(link) is True and p['additional_registry_count']==0 and all(q['counts_as_additional_registry_sheet'] is False for q in link['rows']),'exact linked identity no extra rows');extra['actual_detail_link']=link
  # Run actual source-bound locality in isolated temporary copy, never add historical PDF to registered leaf.
  import revision_locality,shutil
  with tempfile.TemporaryDirectory() as td0:
   x0=Path(td0)/'leaf';shutil.copytree(leaf,x0);shutil.copy2(root/'verification/sixth-wave-author-source/0369/historical-rev01-review.pdf',x0/'rev01-review.pdf')
   orig=revision_locality.ROOT
   try:revision_locality.ROOT=x0;loc=revision_locality.compare()
   finally:revision_locality.ROOT=orig
   need(loc==read(leaf/'revision-locality-proof.json'),'fresh exact revision locality');extra['actual_revision_locality']=loc
 elif g=='ASSEMBLY_LOCAL_DETAILS':
  need(sid=='0373','wrong dispatch');keys=('P1','P2','P3');partsteps=[leaf/(k+'.step') for k in keys];partpdfs=[leaf/(k+'.pdf') for k in keys];d,gs,geo=check.check_model(step);e=check.check_pdf(pdf,d,gs);extra['specification']=check.check_spec(sp,leaf/'specification.csv',leaf/'occurrences.csv');extra['details']={}
  for i,t,q in zip(range(1,4),partsteps,partpdfs):
   ss,gg=check.check_detail_model(t,d,i);extra['details'][f'P{i}']=check.check_detail_pdf(q,ss,gg,i)
  from glyph_audit import review_layer_pair
  extra['glyph']={}
  for q in [pdf,sp,*partpdfs]:
   z=review_layer_pair(q,q);need(not z['overlap_cases'],'fresh actual detail glyph overlap '+q.name);extra['glyph'][q.name]=z
  need(len(geo['actual_XCAF']['occurrences'])==4 and geo['actual_XCAF']['expanded_leaf_occurrence_count']==3,'exact three distinct occurrences + root; linked details not registry rows');extra['additional_registry_count']=0
 else:raise ValueError('unknown author dispatch '+sid)
 if sid in ('0354','0355','0356','0357'):
  from terminal_role_check import check_terminal
  import fitz
  need('terminal_actual_marks' in meta and sha(leaf/'terminal-locality.json')==meta['terminal_correction_sha256'] and sha(leaf/'registry-transition.json')==meta['terminal_registry_transition_sha256'],'exact terminal source handoff')
  with fitz.open(pdf) as doc:marks=check_terminal(doc[0],sid)
  need(len(marks)==meta['terminal_actual_marks'],'actual independently addressed terminal marks');extra['actual_terminal_role_checks']=marks
  extra['historical_actual_terminal_negative_count']=meta['terminal_targeted_negative_count']
 # Exact original linked role inventories; no silent missing or remapping.
 expected_link={'0357':{'specification.pdf','specification.csv','occurrences.csv'},'0359':{'alternate-B.step','specification.pdf','specification.csv','occurrences.csv','state-A-bom.csv','state-B-bom.csv'},'0365':{'alternate-B.step','P1.step','P2.step','P1.pdf','P2.pdf','specification.pdf','specification.csv','occurrences.csv','state-A-bom.csv','state-B-bom.csv','detail-links.json'},'0369':{'P1.step','P2.step','P3.step','P1.pdf','P2.pdf','P3.pdf','specification.pdf','specification.csv','occurrences.csv','detail-links.json'},'0373':{'P1.step','P2.step','P3.step','P1.pdf','P2.pdf','P3.pdf','specification.pdf','specification.csv','occurrences.csv'}}.get(sid,set())
 need(set(linked)==expected_link,'linked exact role set')
 # Author-selected glyph gates on all corresponding physical documents, not just primary.
 if g in ('MODEL4','ASSEMBLY','ASSEMBLY_TWO','ASSEMBLY_DETAILS','ASSEMBLY_THREE_DETAILS'):
  from pdf_glyph_collision_screen import review as glyph_review
  extra['glyph']={}
  for q in [pdf]+[leaf/n for n in linked if n.endswith('.pdf')]:
   v=glyph_review(q);need(v['state']=='NO_SELECTED_INK_OVERLAP' and not v['findings'],'fresh actual glyph overlap '+q.name);extra['glyph'][q.name]=v
 # Fresh author paper width (actual archived physical sidecar policy).
 if meta['paper_width_required']:
  from pdf_paper_line_width_screen import screen
  if sid=='0373':
   widths={q.stem:screen(q) for q in [pdf,sp,*partpdfs]};need(json.loads(json.dumps(widths))==read(leaf/'paper-width-screen.json') and all(z['candidate_paths_below']==0 for w in widths.values() for z in w['pages']),'exact all five current paper-width receipts');extra['paper_width']=widths
  else:
   width=screen(pdf);need(all(q['candidate_paths_below']==0 for q in width['pages']),'author paper line width physical');extra['paper_width']=width
   if sid=='0372':need(json.loads(json.dumps(width))==read(leaf/'paper-width-screen.json'),'exact selected paper-width screen only, not plotter')
 # Actual linked separate specification physical grid and designation.
 if linked:
  import fitz
  from shared_spec_form2 import check_form2
  with fitz.open(sp) as doc:extra['form2_shared']=check_form2(doc[0],r['designation'],r['name']+' Спецификация')
 # Author replay exactly from bound source; reconstruct only when authors
 # actually used this additional fresh STEP witness, never call check.main (writes).
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);q=x/'repeat.pdf'
  if sid in ('0359','0365'):drawing.render(step,alt,q)
  else:drawing.render(step,q)
  need(sha(q)==sha(pdf),'exact archive PDF replay')
  if sid in ('0357','0359','0361','0363','0365','0367','0371'):
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')}
   if sid in ('0357','0361','0363','0367','0371'):
    fresh=x/'fresh.step'
    subprocess.run([sys.executable,'-c','from geometry import make_model; from pathlib import Path; import sys; make_model(Path(sys.argv[1]))',str(fresh)],cwd=leaf,env=env,check=True)
    need(norm(step)==norm(fresh),'fresh normalized STEP mismatch')
    gg=check.check_model(fresh)[2]
    if sid=='0357':need(gg['actual_occurrence_addresses']==geo['actual_occurrence_addresses'],'fresh actual XCAF addresses')
    else:need(gg==geo,'fresh actual CAD evidence mismatch')
    fp=x/'fresh.pdf';drawing.render(fresh,fp);need(sha(fp)==sha(pdf),'fresh independent PDF mismatch')
   else:
    cmd='from geometry import make_model; from pathlib import Path; import sys; x=Path(sys.argv[1]); make_model(x/"A.step","A");make_model(x/"B.step","B")'
    if sid=='0365':cmd+=';from geometry import extract_details;extract_details(x/"A.step",x/"B.step",x/"P1.step",x/"P2.step")'
    subprocess.run([sys.executable,'-c',cmd,str(x)],cwd=leaf,env=env,check=True)
    names=[(step,'A.step'),(alt,'B.step')]+([(p1,'P1.step'),(p2,'P2.step')] if sid=='0365' else [])
    for a0,n in names:need(norm(a0)==norm(x/n),'fresh normalized source '+n)
    gg=check.check_model(x/'A.step',x/'B.step',x/'P1.step',x/'P2.step')[2] if sid=='0365' else check.check_model(x/'A.step',x/'B.step')[2]
    need(gg['states']==geo['states'] and (sid!='0365' or gg['details']==geo['details']),'fresh actual state/definition identity')
    fp=x/'fresh.pdf';drawing.render(x/'A.step',x/'B.step',fp);need(sha(fp)==sha(pdf),'fresh paired PDF exact')
    if sid=='0365':
     import detail_drawing
     for k in ('P1','P2'):
      f=x/f'{k}.pdf';detail_drawing.render_part(x/f'{k}.step',f,k);need(sha(f)==linked[f'{k}.pdf'],'fresh exact detail PDF '+k)
    for st in ('A','B'):
     b=x/f'bom-{st}.csv';drawing.state_bom(b,x/f'{st}.step',st);need(sha(b)==linked[f'state-{st}-bom.csv'],'fresh exact state BOM '+st)
   extra['fresh_normalized_STEP_exact']=True
  if sid=='0369':
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(root/'scripts')};subprocess.run([sys.executable,'-c','from geometry import make_model,extract_details; from pathlib import Path; import sys; f=Path(sys.argv[1]);make_model(f/"repeat.step");extract_details(f/"repeat.step",f/"P1.step",f/"P2.step",f/"P3.step")',str(x)],cwd=leaf,env=env,check=True)
   need(all(norm(t)==norm(x/u) for t,u in zip([step,*partsteps],['repeat.step','P1.step','P2.step','P3.step'])),'fresh normalized linked STEP exact')
   gg=check.check_model(x/'repeat.step',*[x/(k+'.step') for k in keys])[3];need(gg==geo,'fresh actual occurrence and geometry');fp=x/'fresh.pdf';drawing.render(x/'repeat.step',fp);need(sha(fp)==sha(pdf),'fresh exact PDF')
   import detail_drawing
   for k in keys:
    q=x/(k+'.pdf');detail_drawing.render_part(x/(k+'.step'),q,k);need(sha(q)==linked[k+'.pdf'],'fresh linked detail PDF')
   q=x/'fresh-occurrences.csv';drawing.occurrences_csv(q,x/'repeat.step');need(sha(q)==linked['occurrences.csv'],'fresh exact occurrence CSV');extra['fresh_normalized_STEP_exact']=True
  if sid=='0373':
   for i,k,t in zip(range(1,4),keys,partsteps):
    q=x/(k+'.pdf');drawing.detail_render(t,q,i);need(sha(q)==linked[k+'.pdf'],'exact linked detail PDF replay '+k)
  if linked:
   for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:
    q=x/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
 geo.pop('actual_views',None)
 from pdf_form1_aux_gate import review
 full=r.get('drawing_designation',p.get('drawing_designation',p['designation']));need(full in (p['designation'],p['designation']+' СБ'),'full designation authority')
 aux=review(pdf,full,required=True,field26_width_mode=meta['field26_width_mode']);need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
 if sid in ('0365','0369','0373'):
  extra['detail_auxiliary']={}
  for k in (('P1','P2','P3') if sid in ('0369','0373') else ('P1','P2')):
   z=review(leaf/f'{k}.pdf',r['definitions'][k]['designation'],required=True,field26_width_mode='digital');need(z['status']=='CHECKED_SELECTED_GRAPH19_26','linked detail aux '+k);extra['detail_auxiliary'][k]=z
 extra['source_inventory_guard']=guard;extra['external_verification_guard']=external;extra['shared_helper_guard']=verify_imports(root,leaf,mapping,sys.modules)
 validate_leaf(root,leaf,meta)
 return {'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'sixth_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':bool(linked),'linked_sha256':linked,'historical_report_sha256':sha(leaf/'report.json'),'historical_report_negative_count':meta['negative_count_observed'],'manufacturing_release_allowed':False},'manufacturing_release_allowed':False}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
 print(json.dumps(run(R,args.profile,args.step,args.pdf,args.passport),ensure_ascii=False,allow_nan=False))
