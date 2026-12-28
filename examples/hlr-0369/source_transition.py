"""Independent authorial rev02 semantic amendment gate, no design changes."""
from pathlib import Path
import copy,json,hashlib
ROOT=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ORIGINAL='23607e48cff4308ff2cbe99a6d46d61b28149542a2b02c5383aa09688b05d61b'
REVIEWED='b03394754059c400fd625353dd87e40c125bcd5f5a00c46cc70e41d74795f5a8'
AMEND='b886fbd9a142e604a6995b8c56a685e72be54a54e84b7bb6d46c701e61d4ffdb'
ANALYTIC='5895c75210183d72aff7c4c445183da55f9de30630fab450e7c6fe9a93c3afa7'
def semantic_gate(original,amended,oldproof,newproof,actual):
 # Exact permitted delta, and no inferred design intent or process/tolerance.
 assert amended['revision']=='02' and original['revision']=='01'
 base=copy.deepcopy(amended);amendment=base.pop('source_amendment');base['revision']='01'
 assert amendment['exact_numerical_geometry_and_unknown_fields_unchanged'] is True and amendment['no_new_design_intent'] is True
 assert base['sections'][0]['features'][0]=='pocket A; rear boundary of rectangular insert P2 lies on y=38; P2 is visible unsectioned behind cutting plane, B-B and C-C cut P2 interior'
 base['sections'][0]['features'][0]=original['sections'][0]['features'][0]
 assert base==original,'author rev02 changes only revision metadata and exact source section wording; no other design information'
 # Original analytic source retained; one exact mathematical boundary point clarified.
 b=copy.deepcopy(newproof);old=oldproof['0369'];new=b['0369']
 assert new['raw_sha256']==AMEND
 hit=[q for q in new['probes'] if q['id']=='pocket_gap' and q['xyz']==[77,38,10]];assert len(hit)==1
 q=hit[0];assert q['material_P1_P2_P3']==[False,False,None] and q['boundary_role']=='exact actual P3 boundary (interior/void undefined); require planar face + two-sided actual points'
 assert q['independent_offsets']==[{'xyz':[76.9,38,10],'material_P1_P2_P3':[False,False,False]},{'xyz':[77.1,38,10],'material_P1_P2_P3':[False,False,True]}]
 q['material_P1_P2_P3']=[False,False,False];q.pop('boundary_role');q.pop('independent_offsets');new['raw_sha256']=old['raw_sha256']
 assert b==oldproof,'only one boundary point semantic delta; all other source analytic data intact'
 aa=copy.deepcopy(actual);prov=aa.pop('source_plan_provenance');sec=aa.pop('actual_section_interpretation');point=aa.pop('actual_boundary_probe_interpretation');det=aa.pop('linked_detail_revisions')
 assert aa==amended,'actual authority equal to corrected source beyond explicit proof metadata'
 assert prov['sha256']==ORIGINAL and prov['authored_revision02_sha256']==AMEND and prov['original_reviewed_revision01_sha256']==REVIEWED and prov['no_nominal_changes'] is True
 assert sec['status']=='AUTHOR_CORRECTED_EDUCATIONAL_ASSERTION' and sec['exact_plane_preserved']=='y=38' and sec['P2_extent_y']==[16,38]
 assert point['status']=='AUTHOR_CORRECTED_BOUNDARY_UNDEFINED' and point['corrected_expected']==[False,False,None] and point['xyz']==[77,38,10]
 assert {k:det[k] for k in ('P1','P2','P3')}=={'P1':'01','P2':'01','P3':'01'} # unchanged linked documents, not revised geometry
 assert all(v is None for v in aa['unknown_fields'].values()) and aa['manufacturing_release_allowed'] is False
 return True
def check_transition():
 assert sha(ROOT/'source-requirements.json')==ORIGINAL and sha(ROOT/'rev01-reviewed-requirements.json')==REVIEWED and sha(ROOT/'source-requirements-rev02.json')==AMEND and sha(ROOT/'source-analytic-rev02.json')==ANALYTIC
 get=lambda f:json.loads((ROOT/f).read_text())
 orig=get('source-requirements.json');am=get('source-requirements-rev02.json');op=get('source-analytic.json');np=get('source-analytic-rev02.json');act=get('requirements.json')
 rev=get('rev01-review-passport.json');assert rev['source_semantic_review_required'] is True and rev['revision']=='01' and rev['profile_requirements_sha256']==REVIEWED
 assert semantic_gate(orig,am,op,np,act)
 return orig,am,op,np,act
if __name__=='__main__':
 orig,am,op,np,act=check_transition();neg=[]
 for key,fn in [('old_A_semantics',lambda a,b,c:a['sections'][0]['features'].__setitem__(0,orig['sections'][0]['features'][0])),('plane_change',lambda a,b,c:a['sections'][0].__setitem__('plane','y=37')),('source_numeric_change',lambda a,b,c:a['definitions']['P2']['local_xyz'][1].__setitem__(0,37)),('invented_load',lambda a,b,c:a['unknown_fields'].__setitem__('load',10)),('old_boundary_false',lambda a,b,c:next(q for q in b['0369']['probes'] if q['id']=='pocket_gap' and q['xyz']==[77,38,10]).__setitem__('material_P1_P2_P3',[False,False,False])),('wrong_offset',lambda a,b,c:next(q for q in b['0369']['probes'] if q['id']=='pocket_gap' and q['xyz']==[77,38,10])['independent_offsets'][0]['xyz'].__setitem__(0,77.0)),('fake_review_closed_without_corrected_actual',lambda a,b,c:c['actual_section_interpretation'].__setitem__('status','REVIEW_SOURCE_WORDING')),('invented_detail_revision',lambda a,b,c:c['linked_detail_revisions'].__setitem__('P3','02'))]:
  a,b,c=[copy.deepcopy(v) for v in (am,np,act)];fn(a,b,c)
  try:semantic_gate(orig,a,op,b,c)
  except (AssertionError,ValueError):neg.append(key)
  else:raise AssertionError(('accepted semantic mutation',key))
 r={'original_source_sha256':ORIGINAL,'immutable_reviewed_rev01_sha256':REVIEWED,'authored_rev02_source_sha256':AMEND,'corrected_source_analytic_sha256':ANALYTIC,'actual_authority_sha256':sha(ROOT/'requirements.json'),'semantic_gate_pass':True,'exact_original_numeric_geometry_unchanged':True,'negative_count':len(neg),'negatives':neg,'status':'AUTHOR_CORRECTED_EDUCATIONAL_SOURCE_ONLY_PENDING_ACTUAL_REPLAY','manufacturing_release_allowed':False}
 (ROOT/'source-transition-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
