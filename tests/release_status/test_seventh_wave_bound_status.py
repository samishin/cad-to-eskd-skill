"""Actual current exact author evidence; light metadata negatives only."""
import unittest,sys,tempfile,json,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import release_status as rs
from seventh_wave_routes import PROFILES
class Seventh(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.reg=ROOT/'examples/corpus-v1.json';cls.snap=rs.registry_snapshot(ROOT,cls.reg);cls.v=ROOT/'verification';cls.spec=rs.read(cls.v/'spec-form2-current.json');cls.p=next(x for x in PROFILES.values()if x['sid']=='0374')
 def test_actual_fixed_rows_and_spec(self):
  self.assertTrue({'СПУРВ.'+s for s in ('0374','0375','0376','0377')}<=set(self.snap['rows']))
  self.assertEqual(rs.spec_screen_status(self.v/'spec-form2-current.json',self.snap)['passed'],len(self.spec['sheets']))
 def test_pending_rejected(self):
  v=self.p['status'];self.p['status']='AUTHOR_PENDING'
  try:
   with self.assertRaises(rs.Invalid):rs.registry_snapshot(ROOT,self.reg)
  finally:self.p['status']=v
 def test_missing_fixed_source_inventory_rejected(self):
  v=self.p['files'];self.p['files']={k:h for k,h in v.items()if not k.endswith('/drawing.py')}
  try:
   with self.assertRaises(ValueError):rs.registry_snapshot(ROOT,self.reg)
  finally:self.p['files']=v
 def spec_mutation(self,modify):
  q=copy.deepcopy(self.spec);modify(q)
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'spec.json';p.write_text(json.dumps(q))
   with self.assertRaises(rs.Invalid):rs.spec_screen_status(p,self.snap)
 def test_wrong_document_designation(self):
  self.spec_mutation(lambda q:next(v for v in q['sheets']if v['id']=='СПУРВ.0377').__setitem__('document_designation','СПУРВ.0377.001'))
 def test_missing_root_spec(self):
  self.spec_mutation(lambda q:q['sheets'].remove(next(v for v in q['sheets']if v['id']=='СПУРВ.0375')))
 def test_detail_is_not_spec(self):
  def extra(q):
   a=copy.deepcopy(next(v for v in q['sheets']if v['id']=='СПУРВ.0377'));a['spec_path']='examples/hlr-0377/P1.pdf';q['sheets'].append(a);q['passed']+=1
  self.spec_mutation(extra)
 def test_exact_paper_width(self):
  from pdf_paper_line_width_screen import screen
  for s in ('0374','0376'):
   leaf=ROOT/f'examples/hlr-{s}';actual=json.loads(json.dumps(screen(leaf/f'SPURV-{s}.pdf')));self.assertEqual(actual,rs.read(leaf/'paper-width-screen.json'))
if __name__=='__main__':unittest.main()

class SemanticClosure(unittest.TestCase):
 def test_original_and_actual_source_boundary(self):
  p=ROOT/'examples/hlr-0379';a=rs.read(p/'source-requirements.json');b=rs.read(p/'requirements.json');c=rs.read(p/'semantic-closure.json');d=rs.read(p/'corpus-passport.json');q=rs.read(p/'report.json')
  self.assertEqual(a['geometry'],b['geometry']);self.assertEqual(a['unknown_fields'],b['unknown_fields']);self.assertEqual(c['status'],'CLOSED_EDUCATIONAL_ONLY');self.assertEqual(c['old_A'],a['views']['А-А']);self.assertEqual(c['new_A'],b['views']['А-А']);self.assertEqual(c['actual_probes'],{'x5_z4_y39.9':False,'x5_z4_y40.1':True,'interior_cut_areas':[80,560]});self.assertFalse(d['source_semantic_review_required']);self.assertFalse(q['source_semantic_review_required'])
 def test_0379_omitted_semantic_closure_rejected(self):
  m=next(x for x in PROFILES.values()if x['sid']=='0379');v=m['files'];m['files']={k:h for k,h in v.items()if not k.endswith('/semantic-closure.json')}
  try:
   with self.assertRaises(ValueError):rs.registry_snapshot(ROOT,ROOT/'examples/corpus-v1.json')
  finally:m['files']=v
 def test_0378_actual_paper_width(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0378';self.assertEqual(json.loads(json.dumps(screen(p/'SPURV-0378.pdf'))),rs.read(p/'paper-width-screen.json'))

class NextPair(unittest.TestCase):
 def test_0380_actual_paper_width_and_supplemental_binding(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0380';self.assertEqual(json.loads(json.dumps(screen(p/'SPURV-0380.pdf'))),rs.read(p/'paper-width-screen.json'));r=rs.read(p/'address-trap-proof.json');self.assertEqual(r['step_sha256'],rs.read(p/'corpus-passport.json')['step_sha256']);self.assertEqual(set(r['cases']),{'L_mirror','R_mirror','F_rotate','F_shift'});self.assertTrue(all(v['actual_valid_STEP'] and abs(v['volume_delta_mm3'])<1e-5 and v['actual_changed_address_probes'] for v in r['cases'].values()))
 def test_0381_source_only_metadata_changes(self):
  p=ROOT/'examples/hlr-0381';a=rs.read(p/'source-requirements.json');b=rs.read(p/'requirements.json');self.assertEqual(a['geometry'],b['geometry']);self.assertEqual(a['unknown_fields'],b['unknown_fields']);self.assertEqual(a['views'],b['views']);self.assertFalse(rs.read(p/'corpus-passport.json')['source_semantic_review_required'])

class SharedAssembly(unittest.TestCase):
 def test_0382_actual_shared_definition_and_exact_links(self):
  p=ROOT/'examples/hlr-0382';q=rs.read(p/'report.json');r=rs.read(p/'requirements.json');d=rs.read(p/'corpus-passport.json');inv=q['cad']['actual_XCAF'];a={x['occurrence_name_observed']:x for x in inv['occurrences']if x['kind']=='leaf'};self.assertEqual(inv['root_count'],1);self.assertEqual(inv['expanded_leaf_occurrence_count'],3);self.assertEqual(inv['unique_leaf_definition_count'],2);self.assertEqual(a['INSERT_A']['definition_label'],a['INSERT_B']['definition_label']);self.assertNotEqual(a['INSERT_A']['address_xcaf'],a['INSERT_B']['address_xcaf']);self.assertEqual(r['assembly']['BOM'][1]['quantity'],2);self.assertEqual(len(d['linked_sha256']),7)
 def test_0382_physical_widths_all_four(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0382';actual={n:screen(p/n)for n in ('specification.pdf','SPURV-0382.pdf','P1.pdf','P2.pdf')};self.assertEqual(json.loads(json.dumps(actual)),rs.read(p/'paper-width-screen.json'))
 def test_0382_detail_not_root_specification(self):
  s=rs.registry_snapshot(ROOT,ROOT/'examples/corpus-v1.json');q=rs.read(ROOT/'verification/spec-form2-current.json');a=copy.deepcopy(next(v for v in q['sheets']if v['id']=='СПУРВ.0382'));a['spec_path']='examples/hlr-0382/P2.pdf';q['sheets'].append(a);q['passed']+=1
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'q.json';p.write_text(json.dumps(q))
   with self.assertRaises(rs.Invalid):rs.spec_screen_status(p,s)
 def test_0123_historical_report_not_overwritten(self):
  import hashlib
  p=ROOT/'examples/hlr-0123/report.json';q=ROOT/'verification/live-cut-third3/examples/hlr-0123/report.json'
  self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'06ff940c6777f9d7136a44cf189981244650d8b5b48f095a74080ec95622271b');self.assertEqual(hashlib.sha256(q.read_bytes()).hexdigest(),'44440cdd2b0aee8f9804380140b0c848c407c9882a68159c2115e84c2586d257')

class MorePartProofs(unittest.TestCase):
 def test_0384_actual_paper_width_and_address_probes(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0384';self.assertEqual(json.loads(json.dumps(screen(p/'SPURV-0384.pdf'))),rs.read(p/'paper-width-screen.json'));r=rs.read(p/'address-trap-proof.json');self.assertEqual(r['step_sha256'],rs.read(p/'corpus-passport.json')['step_sha256']);self.assertEqual(set(r['cases']),{'slope_y','T_shift','B_shift','B_through','mirror_all'});self.assertEqual(sum(len(x['actual_changed_address_probes'])for x in r['cases'].values()),339)
 def test_0385_actual_mark_clearance_receipt(self):
  import hashlib
  p=ROOT/'examples/hlr-0385';q=rs.read(p/'mark-clearance-proof.json');self.assertEqual(hashlib.sha256((p/'mark-clearance-proof.json').read_bytes()).hexdigest(),rs.read(p/'corpus-passport.json')['mark_clearance_proof_sha256']);self.assertEqual(q['old_BV']['BV_stem_overlap_mm'],[1.,1.]);self.assertGreater(q['old_A']['A_tick_axis_overlap_mm'],6.7);self.assertEqual(q['corrected'],{'BV_stem_overlap_mm':[0.,0.],'A_tick_axis_overlap_mm':0.})

class FurtherPartAssembly(unittest.TestCase):
 def test_0386_actual_paper_width_and_address_probes(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0386';self.assertEqual(json.loads(json.dumps(screen(p/'SPURV-0386.pdf'))),rs.read(p/'paper-width-screen.json'));r=rs.read(p/'address-trap-proof.json');self.assertEqual(r['step_sha256'],rs.read(p/'corpus-passport.json')['step_sha256']);self.assertEqual(set(r['cases']),{'A_reverse','A_shift','B_reverse','C_shift'});self.assertEqual(sum(len(x['actual_changed_address_probes'])for x in r['cases'].values()),116);pdf=rs.read(p/'report.json')['pdf'];self.assertEqual(pdf['actual_cut_role_arrows'],10);self.assertEqual(pdf['actual_sight_role_arrows'],3)
 def test_0387_actual_contact_and_link_scope(self):
  import hashlib
  p=ROOT/'examples/hlr-0387';a=rs.read(p/'corpus-passport.json');q=rs.read(p/'supplemental-proof.json');self.assertEqual(a['supplemental_proof_sha256'],hashlib.sha256((p/'supplemental-proof.json').read_bytes()).hexdigest());self.assertEqual(a['additional_registry_count'],0);self.assertEqual(a['issued_local_detail_document_count'],2);self.assertEqual(len(a['linked_sha256']),8);self.assertTrue(q['seam_gap']['rejected'] and q['seam_overlap']['rejected']);self.assertGreater(q['seam_gap']['distance_mm'],.9);self.assertGreater(q['seam_overlap']['overlap_mm3'],1199);self.assertEqual(q['old_position1']['final']['findings'],[])
 def test_0387_detail_not_root_specification(self):
  s=rs.registry_snapshot(ROOT,ROOT/'examples/corpus-v1.json');q=rs.read(ROOT/'verification/spec-form2-current.json');a=copy.deepcopy(next(v for v in q['sheets']if v['id']=='СПУРВ.0387'));a['spec_path']='examples/hlr-0387/P1.pdf';q['sheets'].append(a);q['passed']+=1
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'q.json';p.write_text(json.dumps(q))
   with self.assertRaises(rs.Invalid):rs.spec_screen_status(p,s)

class FinalSolidPair(unittest.TestCase):
 def test_0388_actual_paper_width_and_address_probes(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0388';self.assertEqual(json.loads(json.dumps(screen(p/'SPURV-0388.pdf'))),rs.read(p/'paper-width-screen.json'));r=rs.read(p/'address-trap-proof.json');self.assertEqual(r['step_sha256'],rs.read(p/'corpus-passport.json')['step_sha256']);self.assertEqual(len(r['cases']),4);self.assertTrue(all(v['actual_valid_STEP'] and abs(v['volume_delta_mm3'])<1e-5 and v['actual_changed_address_probes'] for v in r['cases'].values()))
 def test_0389_0390_0391_authority(self):
  for sid in ('0389','0390','0391'):
   p=ROOT/f'examples/hlr-{sid}';a=rs.read(p/'source-requirements.json');b=rs.read(p/'requirements.json');self.assertEqual(a['geometry'],b['geometry']);self.assertEqual(a['unknown_fields'],b['unknown_fields']);self.assertEqual(a['views'],b['views']);self.assertFalse(rs.read(p/'corpus-passport.json')['source_semantic_review_required'])
 def test_0390_actual_tangent_not_false_contour(self):
  p=ROOT/'examples/hlr-0390';r=rs.read(p/'report.json');self.assertTrue(r['pdf']['actual_V_tangent_false_contour_absent']);self.assertEqual(r['negative_count'],33)
 def test_0372_actual_paper_screen_corrected(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0372';self.assertEqual(json.loads(json.dumps(screen(p/'SPURV-0372.pdf'))),rs.read(p/'paper-width-screen.json'));r=rs.read(p/'center-width-locality.json');self.assertEqual(len(r['actual_selected_width_only_path_changes']),50);self.assertTrue(r['exact_texttrace']);self.assertTrue(all(q['outside']==0 for q in r['raster_locality']))

class FinalComplete(unittest.TestCase):
 def test_0392_actual_topology_and_extension_receipt(self):
  p=ROOT/'examples/hlr-0392';a=rs.read(p/'corpus-passport.json');q=rs.read(p/'report.json');e=rs.read(p/'address-dimension-proof.json');self.assertEqual(len(a['linked_sha256']),7);self.assertEqual(a['linked_sha256'],q['linked_sha256']);self.assertEqual(q['cad']['actual_XCAF']['expanded_leaf_occurrence_count'],2);self.assertEqual(q['cad']['actual_XCAF']['unique_leaf_definition_count'],2);self.assertAlmostEqual(sum(x[-1] for x in q['cad']['contacts']),880);self.assertTrue(q['cad']['actual_volume_interference_zero']);self.assertEqual(sum(v['actual_extension_segments'] for k,v in e.items()if k.endswith('.pdf')),28);self.assertEqual(sum(v['actual_ink_samples'] for k,v in e.items()if k.endswith('.pdf')),84);self.assertTrue(e['masked_extension_negative'])
 def test_0392_root_spec_and_exact_four_paper_widths(self):
  from pdf_paper_line_width_screen import screen
  p=ROOT/'examples/hlr-0392';actual={n:screen(p/n)for n in ('specification.pdf','SPURV-0392.pdf','P1.pdf','P2.pdf')};self.assertEqual(json.loads(json.dumps(actual)),rs.read(p/'paper-width-screen.json'));self.assertTrue(all(x['candidate_paths_below']==0 for v in actual.values()for x in v['pages']))
 def test_0393_actual_projection_proof(self):
  import hashlib
  p=ROOT/'examples/hlr-0393';a=rs.read(p/'corpus-passport.json');g=rs.read(p/'projection-proof.json');self.assertEqual(a['projection_proof_sha256'],hashlib.sha256((p/'projection-proof.json').read_bytes()).hexdigest());self.assertTrue(all(g[k]['old_rejected_as_circular_projection'] for k in ('T','R','D')));self.assertEqual(len(g['glyph_overlap']['old']['findings']),2);self.assertEqual(g['glyph_overlap']['final']['findings'],[])
 def test_358_coverage_planning_only(self):
  from corpus_coverage import coverage
  from eighth_wave_routes import PROFILES as eighth_profiles
  current=rs.read(ROOT/'examples/corpus-v1.json');historical=dict(current);historical['sheets']=[x for x in current['sheets'] if x['profile'] not in eighth_profiles]
  c=coverage(historical);self.assertEqual(c['registered'],358);self.assertIsNone(c['verified']);self.assertEqual(c['unclassified'],[]);self.assertEqual(sum(x['registered']for x in c['categories'].values()),358)
  live=coverage(current);self.assertEqual(live['registered'],len(current['sheets']));self.assertIsNone(live['verified']);self.assertEqual(live['unclassified'],[]);self.assertEqual(sum(x['registered']for x in live['categories'].values()),len(current['sheets']))
