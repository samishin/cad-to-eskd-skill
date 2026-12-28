"""Synthetic small byte fixtures, not a CAD/ESKD validation; no project writes."""
import tempfile,unittest,json,copy,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from release_status import status,digest,registry_snapshot,source_snapshot,canon,counts,Invalid,run_capture,parallel_snapshot

def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2));return p
class Test(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.b=self.root/'examples';self.b.mkdir();self.reg=self.b/'corpus-v1.json';self.rep=self.root/'full.json';self.st=self.root/'stamp.json';self.an=self.root/'ann.json';self.receipt=self.root/'receipt.json';self.rows=[];self.reports=[];self.stamps=[]
  for i in [1,2]:
   sid='СПУРВ.%04d'%i;d=self.b/str(i);d.mkdir();step=d/'in.step';pdf=d/'sheet.pdf';req=d/'requirements.json';step.write_bytes(f'STEP fixture {i}'.encode());pdf.write_bytes(f'PDF fixture {i}'.encode());write(req,{'designation':sid,'step_sha256':digest(step),'manufacturing_release_allowed':False})
   row={'id':sid,'profile':'flange','status':'training','step':str(step.relative_to(self.root)),'pdf':str(pdf.relative_to(self.root)),'requirements':str(req.relative_to(self.root)),'cad_sha256':digest(step),'pdf_sha256':digest(pdf),'requirements_sha256':digest(req)};self.rows.append(row)
   self.reports.append({'id':sid,'profile':'flange','pdf_sha256':row['pdf_sha256'],'status':'passed','evidence':{'pdf_sha256':row['pdf_sha256'],'audit':'fixture'},'normative_screen':{'scope':'selected','complete_normative_review':False,'findings':[]}})
   self.stamps.append({'id':sid,'pdf':row['pdf'],'sha256':row['pdf_sha256'],'registry_pdf_match':True,'release_checked':False,'authority':{'sources':[row['requirements']]},'errors':[{'code':'EMPTY_9','detail':'Unknown org'}],'review':[{'code':'RELEASE_REQUISITES_UNVERIFIED','detail':'No signature'}]})
  self.registry={'schema':1,'target':500,'sheets':self.rows};self.report={'target':500,'verified_training_sheets':2,'sheets':self.reports,'manufacturing_release_allowed':False,'normative_screen_flag_count':0,'complete_normative_review':False};self.stamp={'total':2,'errors':{'EMPTY_9':2},'review':{'RELEASE_REQUISITES_UNVERIFIED':2},'sheets':self.stamps};self.flush()
 def tearDown(self):self.t.cleanup()
 def flush(self):write(self.reg,self.registry);write(self.rep,self.report);write(self.st,self.stamp)
 def run_status(self,**kw):return status(self.root,self.reg,self.rep,self.st,**kw)
 def assert_block(self,r,area):self.assertEqual(r['release_status'],'BLOCKED');self.assertFalse(r['manufacturing_release_allowed']);self.assertIn(area,[e['area'] for e in r['errors']])
 def test_valid_training_not_release(self):
  r=self.run_status();self.assertEqual(r['release_status'],'TRAINING_PDF_EVIDENCE_CURRENT_INPUT_BINDING_UNKNOWN');self.assertIsNone(r['corpus']['verified_training_sheets']);self.assertEqual(r['corpus']['matched_pdf_profile_pass_count'],2);self.assertEqual(r['stamp_screen']['error_count'],2);self.assertFalse(r['manufacturing_release_allowed']);self.assertEqual(r['capabilities']['draft_generator_count'],16);self.assertIn('opposed_inner_cone_spindle',r['capabilities']['draft_generators']);self.assertEqual(r['annotations']['status'],'UNKNOWN_NOT_PROVIDED')
 def roughness_fixture(self):
  states=['REVIEW_GENERAL_OR_BRACKET_RATIO','UNKNOWN_NO_PRINTED_RA_CANDIDATE'];return {'schema':1,'manufacturing_release_allowed':False,'counts':{k:1 for k in states},'sheets':[{'id':r['id'],'pdf_sha':r['pdf_sha256'],'state':k} for r,k in zip(self.rows,states)]}
 def test_roughness_screen_bound_review_not_release(self):
  p=write(self.root/'rough.json',self.roughness_fixture());r=self.run_status(roughness_screen=p);self.assertEqual(r['roughness_screen']['status'],'CURRENT_SCREEN_ONLY');self.assertEqual(r['roughness_screen']['review_count'],1);self.assertEqual(r['roughness_screen']['unknown_count'],1);self.assertFalse(r['manufacturing_release_allowed']);self.assertFalse(r['errors'])
 def test_roughness_stale_pdf(self):
  x=self.roughness_fixture();x['sheets'][0]['pdf_sha']='0'*64;self.assert_block(self.run_status(roughness_screen=write(self.root/'rough.json',x)),'roughness_screen')
 def test_roughness_forged_counts(self):
  x=self.roughness_fixture();x['counts']={};self.assert_block(self.run_status(roughness_screen=write(self.root/'rough.json',x)),'roughness_screen')
 def test_roughness_duplicate_row(self):
  x=self.roughness_fixture();x['sheets'][1]=x['sheets'][0];self.assert_block(self.run_status(roughness_screen=write(self.root/'rough.json',x)),'roughness_screen')
 def diversity_fixture(self):
  sig=lambda v:[{'volume_mm3':v,'face_area_by_type_mm2':[['PLANE',2.0]],'face_count':1,'edge_count':4,'vertex_count':4}]
  return {'schema':1,'manufacturing_release_allowed':False,'manifest_sha256':digest(self.reg),'registered':2,'observed':2,'unknown':0,'candidate_pairs':[],'rows':[{'id':r['id'],'profile':r['profile'],'cad_sha256':r['cad_sha256'],'status':'observed','signature':sig(v)} for r,v in zip(self.rows,[1.0,5.0])]}
 def test_diversity_current_screen_no_claim(self):
  x=self.diversity_fixture();r=self.run_status(diversity_screen=write(self.root/'div.json',x));self.assertEqual(r['diversity_screen']['observed'],2);self.assertEqual(r['diversity_screen']['candidate_pairs'],[]);self.assertFalse(r['manufacturing_release_allowed'])
 def test_diversity_stale(self):
  x=self.diversity_fixture();x['rows'][0]['cad_sha256']='a'*64;self.assert_block(self.run_status(diversity_screen=write(self.root/'div.json',x)),'diversity_screen')
 def test_diversity_candidate_not_omitted(self):
  x=self.diversity_fixture();x['rows'][1]['signature']=x['rows'][0]['signature'];self.assert_block(self.run_status(diversity_screen=write(self.root/'div.json',x)),'diversity_screen');x['candidate_pairs']=[{'a':self.rows[0]['id'],'b':self.rows[1]['id'],'same_declared_profile':True,'classification':'review_near_duplicate_intrinsic_signature'}];r=self.run_status(diversity_screen=write(self.root/'div.json',x));self.assertEqual(len(r['diversity_screen']['candidate_pairs']),1);self.assertFalse(r['errors'])
 def test_diversity_unknown_not_observed(self):
  x=self.diversity_fixture();x['rows'][1].update(status='unknown',reason='import error');x['observed']=1;x['unknown']=1;r=self.run_status(diversity_screen=write(self.root/'div.json',x));self.assertEqual(r['diversity_screen']['unknown'],1);self.assertFalse(r['manufacturing_release_allowed'])
 def spec_fixture(self):
  rr=self.rows[0];req=self.root/rr['requirements'];pdf=self.root/rr['pdf'];comp=pdf.with_name('specification.pdf');comp.write_bytes(b'linked spec');v=json.loads(req.read_text());v['specification_sha256']=digest(comp);write(req,v);rr['requirements_sha256']=digest(req);self.flush()
  return {'passed':1,'sheets':[{'id':rr['id'],'spec_path':str(comp.relative_to(self.root)),'spec_sha256':digest(comp),'status':'passed','release_allowed':False,'evidence':{'form2_mm':[185,40],'checked_graphs':['1','2','4','7','8','9','10','11','12','13'],'graph9':'unknown_blank_blocker','graph35':'not_inserted_without_authority','required_segments':24,'organization_verified':False,'release_allowed':False}}]}
 def test_spec_screen_current(self):
  r=self.run_status(spec_screen=write(self.root/'spec.json',self.spec_fixture()));self.assertFalse(r['errors']);self.assertEqual(r['specification_screen']['passed'],1);self.assertFalse(r['manufacturing_release_allowed'])
 def test_spec_screen_unknown(self):
  self.assertEqual(self.run_status()['specification_screen']['status'],'UNKNOWN_NOT_PROVIDED')
 def test_spec_screen_forged_evidence(self):
  x=self.spec_fixture();x['sheets'][0]['evidence']['form2_mm']=[185,55];self.assert_block(self.run_status(spec_screen=write(self.root/'spec.json',x)),'specification_screen')
 def test_spec_screen_bad_hash(self):
  x=self.spec_fixture();x['sheets'][0]['spec_sha256']='0'*64;self.assert_block(self.run_status(spec_screen=write(self.root/'spec.json',x)),'specification_screen')
 def test_spec_screen_missing_duplicate_and_release(self):
  x=self.spec_fixture()
  for y in [{'passed':0,'sheets':[]},{'passed':2,'sheets':x['sheets']*2},{'passed':1,'sheets':[dict(x['sheets'][0],release_allowed=True)]}]:
   self.assert_block(self.run_status(spec_screen=write(self.root/'spec.json',y)),'specification_screen')
 def test_wrong_pdf_hash(self):(self.root/self.rows[0]['pdf']).write_bytes(b'wrong');self.assert_block(self.run_status(),'registry')
 def test_wrong_step_hash(self):(self.root/self.rows[0]['step']).write_bytes(b'wrong');self.assert_block(self.run_status(),'registry')
 def test_wrong_requirement_hash(self):(self.root/self.rows[0]['requirements']).write_text('{}');self.assert_block(self.run_status(),'registry')
 def test_forged_hash_rebind_wrong_requirements_step(self):
  p=self.root/self.rows[0]['requirements'];v=json.loads(p.read_text());v['step_sha256']='0'*64;write(p,v);self.rows[0]['requirements_sha256']=digest(p);self.flush();self.assert_block(self.run_status(),'registry')
 def test_stale_report(self):self.reports[0]['pdf_sha256']='0'*64;self.flush();self.assert_block(self.run_status(),'verification')
 def test_fake_count(self):self.report['verified_training_sheets']=500;self.flush();self.assert_block(self.run_status(),'verification')
 def test_missing_evidence(self):del self.reports[0]['evidence'];self.flush();self.assert_block(self.run_status(),'verification')
 def test_wrong_evidence_pdf(self):self.reports[0]['evidence']['pdf_sha256']='0'*64;self.flush();self.assert_block(self.run_status(),'verification')
 def test_insufficient_verification_rows(self):self.report['sheets']=self.reports[:1];self.report['verified_training_sheets']=1;self.flush();self.assert_block(self.run_status(),'verification')
 def test_extra_report_reference(self):self.reports.append(dict(self.reports[0],id='СПУРВ.9999'));self.report['verified_training_sheets']=3;self.flush();self.assert_block(self.run_status(),'verification')
 def test_duplicate_reference(self):self.reports.append(self.reports[0]);self.report['verified_training_sheets']=3;self.flush();self.assert_block(self.run_status(),'verification')
 def test_invalid_claim_release(self):self.report['manufacturing_release_allowed']=True;self.flush();self.assert_block(self.run_status(),'verification')
 def test_unsupported_mode(self):self.assert_block(self.run_status(mode='production'),'registry')
 def test_unsupported_profile(self):self.rows[0]['profile']='all_parts_universal';self.flush();self.assert_block(self.run_status(),'registry')
 def test_path_escape(self):self.rows[0]['pdf']='../outside.pdf';self.flush();self.assert_block(self.run_status(),'registry')
 def test_stamp_stale(self):self.stamps[0]['sha256']='0'*64;self.flush();self.assert_block(self.run_status(),'stamp_screen')
 def test_stamp_extra_authority(self):self.stamps[0]['authority']['sources'].append('examples/1/in.step');self.flush();self.assert_block(self.run_status(),'stamp_screen')
 def test_stamp_count_fake(self):self.stamp['errors']['EMPTY_9']=0;self.flush();self.assert_block(self.run_status(),'stamp_screen')
 def test_missing_normative_screen(self):del self.reports[0]['normative_screen'];self.flush();self.assert_block(self.run_status(),'verification')
 def test_flag_fake_count(self):self.reports[0]['normative_screen']['findings']=[{'code':'TEST'}];self.flush();self.assert_block(self.run_status(),'verification')
 def test_blocked_profile(self):self.reports[0].update(status='blocked',reason='diagnostic failure');self.report['verified_training_sheets']=1;self.flush();r=self.run_status();self.assertIsNone(r['corpus']['verified_training_sheets']);self.assertEqual(r['corpus']['matched_pdf_profile_pass_count'],1);self.assertEqual(r['release_status'],'BLOCKED')
 def test_companion_actual_req_binding(self):
  rr=self.rows[0];req=self.root/rr['requirements'];passport=req.with_name('corpus-passport.json');write(passport,{'designation':rr['id'],'step_sha256':rr['cad_sha256'],'profile_requirements_sha256':digest(req),'manufacturing_release_allowed':False});rr['requirements']=str(passport.relative_to(self.root));rr['requirements_sha256']=digest(passport);self.stamps[0]['authority']['sources']=[rr['requirements'],str(req.relative_to(self.root))];self.flush();self.assertNotEqual(self.run_status()['release_status'],'BLOCKED');req.write_text('{}');self.assert_block(self.run_status(),'registry')
 def test_explicit_report_input_hashes(self):
  for e,rr in zip(self.reports,self.rows):e['evidence'].update(step_sha256=rr['cad_sha256'],requirements_sha256=rr['requirements_sha256'])
  self.flush();self.assertEqual(self.run_status()['corpus']['input_binding_status'],'CURRENT_EXPLICIT_INPUT_HASHES');self.reports[0]['evidence']['step_sha256']='1'*64;self.flush();self.assert_block(self.run_status(),'verification')
 def make_receipt(self):
  p=self.root/'scripts/verify_corpus.py';p.parent.mkdir();p.write_text('# fixture source only\n');s=registry_snapshot(self.root,self.reg);write(self.receipt,{'schema':1,'kind':'local_verify_corpus_execution','registry_sha256':s['registry_sha256'],'report_sha256':digest(self.rep),'input_snapshot_sha256':s['input_snapshot_sha256'],'files_sha256':s['files_sha256'],'source_code_sha256':source_snapshot(self.root,s),'all_source_files_sha256':parallel_snapshot(self.root,s['rows']),'exit_code':0})
 def test_receipt_ok_and_stale(self):
  self.make_receipt();r=self.run_status(receipt=self.receipt);self.assertEqual(r['corpus']['input_binding_status'],'CURRENT_CAPTURE_RECEIPT');self.assertEqual(r['release_status'],'TRAINING_EVIDENCE_CURRENT');self.assertEqual(r['corpus']['verified_training_sheets'],2);(self.root/'scripts/verify_corpus.py').write_text('# mutated');self.assert_block(self.run_status(receipt=self.receipt),'receipt')
 def test_receipt_wrong_run_exit(self):self.make_receipt();v=json.loads(self.receipt.read_text());v['exit_code']=2;write(self.receipt,v);self.assert_block(self.run_status(receipt=self.receipt),'receipt')
 def make_annot(self):
  row=self.rows[0];c={'objects':3,'ocr_spans':4,'ocr_eligible':4,'ocr_overlapping':0,'structured_ocr_groups':1,'arrows':2,'yolo_rows':5,'raw_arrow_emissions':3,'coincident_arrow_overprints':1};a={'schema':1,'samples':[{'id':'0001','designation':row['id'],'group_id':row['id'],'split':'unassigned','complete_normative_review':False,'source_pdf_sha256':row['pdf_sha256'],'annotation_sha256':'5'*64,'counts':c}],'document_count':1,'source_group_count':1,'counts':dict(c),'manufacturing_release_allowed':False};write(self.an,a);return a
 def test_annotation_current_not_extra_corpus(self):
  self.make_annot();r=self.run_status(annotation=self.an);self.assertEqual(r['annotations']['status'],'CURRENT_SUMMARY_ONLY_OR_PARTIAL');self.assertEqual(r['annotations']['counts']['raw_arrow_emissions'],3);self.assertEqual(r['annotations']['adds_corpus_sheets'],0);self.assertEqual(r['corpus']['matched_pdf_profile_pass_count'],2)
 def make_pilot_bundle(self):
  a=self.make_annot();q=a['samples'][0];row=self.rows[0];b=self.root/'annotation-fixture';b.mkdir();c=q['counts'];doc={'part_group_id':row['id'],'training_only':True,'split':'unassigned','manufacturing_release_allowed':False,'counts':c,'source':{'pdf_sha256':row['pdf_sha256'],'requirements_sha256':row['requirements_sha256'],'step_sha256':{'in.step':row['cad_sha256']}},'objects':[{}]*c['objects'],'ocr_spans':[{}]*c['ocr_spans'],'arrow_tips':[{}]*c['arrows']};write(b/'annotations.json',doc)
  for n in ('sheet.png','overlay.png','classes.txt'):(b/n).write_bytes(b'fixture')
  (b/'labels.txt').write_text('0 0 0 0 0\n'*c['yolo_rows']);q['bundle_path']='annotation-fixture';q['annotation_sha256']=digest(b/'annotations.json');q['bundle_files_sha256']={x.name:digest(x) for x in b.iterdir()};write(self.an,a);return a,b
 def test_pilot_bundle_current_exact(self):
  self.make_pilot_bundle();r=self.run_status(annotation=self.an);self.assertEqual(r['annotations']['status'],'CURRENT_BUNDLES_HASH_VERIFIED');self.assertEqual(r['annotations']['bundle_hash_verified_count'],1)
 def test_pilot_bundle_optional_missing_not_claimed(self):
  import shutil
  a,b=self.make_pilot_bundle();shutil.rmtree(b);r=self.run_status(annotation=self.an);self.assertEqual(r['annotations']['status'],'CURRENT_SUMMARY_ONLY_OR_PARTIAL');self.assertEqual(r['annotations']['bundle_hash_verified_count'],0)
 def test_pilot_bundle_extra_or_tampered(self):
  a,b=self.make_pilot_bundle();(b/'labels.txt').write_bytes(b'tamper');self.assert_block(self.run_status(annotation=self.an),'annotation_summary')
 def test_pilot_bundle_rehashed_wrong_source(self):
  a,b=self.make_pilot_bundle();x=json.loads((b/'annotations.json').read_text());x['source']['step_sha256']={'in.step':'a'*64};write(b/'annotations.json',x);a['samples'][0]['annotation_sha256']=digest(b/'annotations.json');a['samples'][0]['bundle_files_sha256']['annotations.json']=digest(b/'annotations.json');write(self.an,a);self.assert_block(self.run_status(annotation=self.an),'annotation_summary')
 def test_stale_annotation(self):a=self.make_annot();a['samples'][0]['source_pdf_sha256']='0'*64;write(self.an,a);self.assert_block(self.run_status(annotation=self.an),'annotation_summary')
 def test_fake_annotation_count(self):a=self.make_annot();a['counts']['objects']=100;write(self.an,a);self.assert_block(self.run_status(annotation=self.an),'annotation_summary')
 def test_wrong_raw_emission_count(self):a=self.make_annot();a['samples'][0]['counts']['raw_arrow_emissions']=4;write(self.an,a);self.assert_block(self.run_status(annotation=self.an),'annotation_summary')
 def test_extra_annotation_ref(self):a=self.make_annot();a['samples'][0]['group_id']='СПУРВ.9999';write(self.an,a);self.assert_block(self.run_status(annotation=self.an),'annotation_summary')
 def make_parallel(self):
  s=registry_snapshot(self.root,self.reg);f=parallel_snapshot(self.root,s['rows']);h=hashlib.sha256(json.dumps(f,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
  self.report.update(parallel_scope='verified exact scope',cross_worker_duplicate_ids=[],manifest_sha256=digest(self.reg),source_snapshot_sha256=h,source_snapshot_file_count=len(f),workers=2,worker_sizes=[1,1]);
  for row,rr in zip(self.reports,self.rows):row['cad_sha256']=rr['cad_sha256'];row['requirements_sha256']=rr['requirements_sha256']
  self.flush()
 def test_parallel_exact_snapshot(self):
  self.make_parallel();r=self.run_status();self.assertEqual(r['release_status'],'TRAINING_EVIDENCE_CURRENT');self.assertEqual(r['corpus']['input_binding_status'],'CURRENT_PARALLEL_SNAPSHOT');self.assertEqual(r['corpus']['verified_training_sheets'],2)
 def test_parallel_source_snapshot_stale(self):self.make_parallel();(self.b/'added-step.step').write_bytes(b'changed source');self.assert_block(self.run_status(),'verification')
 def test_decorative_icon_not_execution_source(self):
  a=self.root/'assets';a.mkdir();(a/'icon.svg').write_text('decorative one');(a/'a4-form1.svg').write_text('template');self.make_parallel();(a/'icon.svg').write_text('platform changed decoration');r=self.run_status();self.assertEqual(r['release_status'],'TRAINING_EVIDENCE_CURRENT');(a/'a4-form1.svg').write_text('changed real template');self.assert_block(self.run_status(),'verification')
 def test_parallel_row_binding_missing(self):self.make_parallel();del self.reports[0]['cad_sha256'];self.flush();self.assert_block(self.run_status(),'verification')
 def test_parallel_row_binding_stale(self):self.make_parallel();self.reports[0]['cad_sha256']='0'*64;self.flush();self.assert_block(self.run_status(),'verification')
 def test_parallel_worker_count(self):self.make_parallel();self.report['worker_sizes']=[1,2];self.flush();self.assert_block(self.run_status(),'verification')
 def test_parallel_manifest_stale(self):self.make_parallel();self.report['manifest_sha256']='0'*64;self.flush();self.assert_block(self.run_status(),'verification')
 def test_serial_fake_parallel_binding(self):self.reports[0]['cad_sha256']=self.rows[0]['cad_sha256'];self.flush();self.assert_block(self.run_status(),'verification')
 def test_capture_wrapper_stub(self):
  p=self.root/'scripts/verify_corpus.py';p.parent.mkdir();p.write_text('from pathlib import Path\nprint((Path(__file__).parents[1]/"full.json").read_text())\n');rep=self.root/'captured.json';rcp=self.root/'captured-receipt.json';run_capture(self.root,self.reg,rep,rcp,Path('/tmp'),sys.executable);r=status(self.root,self.reg,rep,self.st,receipt=rcp);self.assertEqual(r['corpus']['verified_training_sheets'],2);self.assertEqual(r['corpus']['input_binding_status'],'CURRENT_CAPTURE_RECEIPT')
  with self.assertRaises(Invalid):run_capture(self.root,self.reg,rep,rcp,Path('/tmp'),sys.executable)
 def test_capture_detects_midrun_mutation(self):
  p=self.root/'scripts/verify_corpus.py';p.parent.mkdir();p.write_text('from pathlib import Path\nr=Path(__file__).parents[1]\n(r/"examples/1/in.step").write_bytes(b"mutated")\nprint((r/"full.json").read_text())\n');rep=self.root/'captured.json';rcp=self.root/'captured-receipt.json'
  with self.assertRaises(Invalid):run_capture(self.root,self.reg,rep,rcp,Path('/tmp'),sys.executable)
  self.assertFalse(rep.exists());self.assertFalse(rcp.exists())
 def linked_fixture(self):
  r=self.rows[0];r['profile']='adjustable_measurement_stop_assembly';req=self.root/r['requirements'];v=json.loads(req.read_text());links={}
  for n in ('specification.pdf','specification.csv'):
   f=req.parent/n;f.write_bytes(n.encode());links[n]=digest(f)
  v['linked_sha256']=links;write(req,v);r['requirements_sha256']=digest(req);self.flush();return req,v
 def test_linked_files_bound(self):
  req,v=self.linked_fixture();snapshot=registry_snapshot(self.root,self.reg)
  self.assertEqual(len([k for k in snapshot['files_sha256'] if 'specification' in k]),2)
  (req.parent/'specification.csv').write_text('stale');self.assert_block(self.run_status(),'registry')
 def test_linked_missing_name_rejected(self):
  req,v=self.linked_fixture();del v['linked_sha256']['specification.csv'];write(req,v);self.rows[0]['requirements_sha256']=digest(req);self.flush();self.assert_block(self.run_status(),'registry')
 def test_linked_path_rejected(self):
  req,v=self.linked_fixture();v['linked_sha256']['../sheet.pdf']=self.rows[0]['pdf_sha256'];write(req,v);self.rows[0]['requirements_sha256']=digest(req);self.flush();self.assert_block(self.run_status(),'registry')
 def test_linked_required_even_if_dict_removed(self):
  req,v=self.linked_fixture();del v['linked_sha256'];write(req,v);self.rows[0]['requirements_sha256']=digest(req);self.flush();self.assert_block(self.run_status(),'registry')
 def test_duplicate_json_key(self):self.reg.write_text('{"schema":1,"schema":1,"target":500,"sheets":[]}');self.assert_block(self.run_status(),'registry')
if __name__=='__main__':unittest.main(verbosity=2)
