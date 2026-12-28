import copy, unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from requirement_question_plan import plan,GROUPS,CORE
H='a'*64; S='b'*64; R='03'
def baseline():return {'model_sha256':H,'revision':R,'groups':{}}
def evidence(kind='approved_document',group='size_tolerance',app='required'):
 return {'kind':kind,'model_sha256':H,'revision':R,'source_sha256':S,'source_id':'approved-spec','source_revision':'03','authority_verified':True,'address_verified':True,'revision_applicability_verified':True,'group':group,'disposition':app,'scope_kind':'declared_group_coverage','coverage_verified':True,'coverage_basis':'independent group inventory reviewed','addresses':['scope/explicit/reviewed']}
def declared(app='required',kind='approved_document',group='size_tolerance'):return {'applicability':app,'coverage':'confirmed','summary':'explicit documented scope','conflict':False,'conflict_checked':True,'evidence':[evidence(kind,group,app)]}
def status(x,g='size_tolerance'):return next(r['status'] for r in plan(x)['groups'] if r['group']==g)
class T(unittest.TestCase):
 def test_no_inference(self):
  r=plan(baseline());self.assertEqual(len(r['groups']),18);self.assertEqual({x['status'] for x in r['groups']},{'ask_applicability'});self.assertFalse(r['manufacturing_release_allowed'])
 def test_candidate_not_authority(self):
  for k in ('geometry_only','graphic_pmi','unverified_pdf','image','machine_suggestion','actual_measurement','unknown'):
   with self.subTest(k=k):
    x=baseline();x['groups']['size_tolerance']=declared(kind=k);self.assertEqual(status(x),'ask_authoritative_source')
 def test_authority_complete_not_release(self):
  x=baseline();x['groups']={k:declared(group=k) for k in GROUPS};r=plan(x);self.assertEqual(r['status'],'independent_review_required');self.assertFalse(r['manufacturing_release_allowed']);self.assertFalse(r['auto_assign_requirements'])
 def test_no_exclusion_core(self):
  for k in CORE:
   with self.subTest(k=k):
    x=baseline();x['groups'][k]=declared('not_applicable',group=k);self.assertEqual(status(x,k),'ask_authorized_exclusion')
 def test_exclusion(self):
  x=baseline();x['groups']['coating']=declared('not_applicable',group='coating');self.assertEqual(status(x,'coating'),'declared_exclusion_pending_review');x['groups']['coating']['evidence']=[];self.assertEqual(status(x,'coating'),'ask_authorized_exclusion')
 def test_wrong_binding(self):
  for k,v in [('model_sha256','c'*64),('revision','04'),('source_sha256',''),('source_id',' '),('source_revision',''),('authority_verified',False),('address_verified',False),('addresses',[]),('addresses',[' ']),('addresses',['a','a']),('revision_applicability_verified',False),('group','fits'),('disposition','not_applicable'),('scope_kind','single_surface'),('coverage_verified',False),('coverage_basis',' ')]:
   with self.subTest(k=k):
    x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance']['evidence'][0][k]=v;self.assertEqual(status(x),'ask_authoritative_source')
 def test_incomplete(self):
  for k,v in [('coverage','partial'),('summary',' ')]:
   x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance'][k]=v;self.assertEqual(status(x),'ask_missing_coverage')
 def test_conflict(self):
  x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance']['conflict']=True;self.assertEqual(status(x),'conflict_review')
 def test_reconciliation_required(self):
  for field in ('conflict','conflict_checked'):
   x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance'].pop(field);self.assertEqual(status(x),'ask_conflict_review')
  x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance']['evidence'].append(dict(evidence(),source_id='second',source_revision='B'));x['groups']['size_tolerance'].pop('conflict');self.assertEqual(status(x),'ask_conflict_review')
 def test_no_scope_guess(self):
  x=baseline();x['groups']['coating']=declared('not_applicable',group='coating');x['groups']['coating']['evidence'][0]['scope_kind']='single_feature';self.assertEqual(status(x,'coating'),'ask_authorized_exclusion')
 def test_context_does_not_replace_authority(self):
  x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance']['evidence'].append({'kind':'graphic_pmi'});self.assertEqual(status(x),'declared_coverage_ready_for_independent_review');x['groups']['size_tolerance']['conflict_checked']=False;self.assertEqual(status(x),'ask_conflict_review')
 def test_malformed_enums(self):
  for key,val in [('applicability',[]),('coverage',{}),('conflict','false'),('evidence',[{'kind':[]}])]:
   x=baseline();x['groups']['size_tolerance']=declared();x['groups']['size_tolerance'][key]=val
   with self.assertRaises(ValueError):plan(x)
 def test_bad_input(self):
  for bad in [{},{'model_sha256':H,'revision':R,'groups':{'typo':{}}},{'model_sha256':H,'revision':R,'groups':{'size_tolerance':{'coverage':'yes'}}}]:
   with self.assertRaises(ValueError):plan(bad)
if __name__=='__main__':unittest.main(verbosity=2)
