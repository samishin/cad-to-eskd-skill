"""Bounded evidence gate for detail rows of form 1/1a. No CAD, signing or production release."""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
import hashlib,json,re
from collections import Counter
H=re.compile(r'^[0-9a-f]{64}$')
PAPER={'А'+str(i) for i in range(6)}
DASHES={'','-','—','–'}
PENDING_NOTES={'','Невыпущ.','Не выпущ.','Не выпущено','Не выпущен'}
# Only two explicit branches implemented; other lawful exceptions remain manual review.
BRANCHES={'6.2а','6.2в'}
def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def natural(v):return isinstance(v,int) and not isinstance(v,bool) and v>0
def nonempty(v):return isinstance(v,str) and bool(v.strip()) and v==v.strip()
def same_fields(x,y,keys):return all(x.get(k)==y.get(k) for k in keys)
def hashed(h,blobs):return isinstance(h,str) and H.fullmatch(h) is not None and isinstance(blobs.get(h),bytes) and sha(blobs[h])==h
def unique_object(pairs):
 out={}
 for k,v in pairs:
  if k in out:raise ValueError("duplicate authority field")
  out[k]=v
 return out
def record_matches(h,blobs,record):
 if not hashed(h,blobs):return False
 try:
  actual=json.loads(blobs[h],object_pairs_hook=unique_object)
  return json.dumps(actual,sort_keys=True,separators=(',',':'),ensure_ascii=False)==json.dumps(record,sort_keys=True,separators=(',',':'),ensure_ascii=False)
 except (ValueError,TypeError,UnicodeDecodeError):return False
def scoped_record(entry,part,assembly,kind,values):
 return {'kind':kind,'assembly_designation':assembly['designation'],'assembly_revision':assembly['revision'],'part_designation':part['designation'],'part_revision':part['part_revision'],**values}
def paper_fmt(v):return v.replace('A','А') if isinstance(v,str) else v # only equivalent Latin A in format
def fields_equal(x,fields):return isinstance(x,dict) and set(x)==set(fields)
def only_pending_note(note):return note in PENDING_NOTES
def authority_binding(entry,part,assembly,blobs):
 return isinstance(entry,dict) and same_fields(entry,part,('designation','part_revision','occurrences')) and entry.get('assembly_designation')==assembly['designation'] and entry.get('assembly_revision')==assembly['revision'] and entry.get('assembly_step_sha256')==assembly['step_sha256'] and record_matches(entry.get('authority_sha256'),blobs,{k:v for k,v in entry.items() if k!='authority_sha256'})
def validate_context(assembly,expected,observation,blobs):
 errors=[]
 keys=('designation','revision','step_sha256','drawing_sha256','requirements_sha256','specification_sha256')
 if not fields_equal(assembly,keys):return ['ASSEMBLY_CONTEXT_SCHEMA']
 if not all(nonempty(assembly[k]) for k in keys[:2]):errors.append('ASSEMBLY_ID_REV')
 for k in keys[2:]:
  if not hashed(assembly[k],blobs):errors.append('ASSEMBLY_HASH:'+k)
 if not fields_equal(observation,('assembly_designation','assembly_revision','specification_sha256','rows')):return errors+['SPEC_OBSERVATION_SCHEMA']
 if observation['assembly_designation']!=assembly['designation'] or observation['assembly_revision']!=assembly['revision'] or observation['specification_sha256']!=assembly['specification_sha256']:errors.append('SPEC_ASSEMBLY_REV_BINDING')
 if not isinstance(expected,list) or not isinstance(observation['rows'],list):return errors+['ROW_LIST_SCHEMA']
 if not expected:return errors+['NO_DETAIL_ROWS']
 for p in expected:
  if not fields_equal(p,('position','designation','name','quantity','occurrences','part_revision')):return errors+['EXPECTED_PART_SCHEMA']
  if not all(nonempty(p[k]) for k in ('designation','name')) or not natural(p['position']) or not natural(p['quantity']):errors.append('EXPECTED_PART_VALUES')
  if not isinstance(p['occurrences'],list) or not all(nonempty(x) for x in p['occurrences']) or len(p['occurrences'])!=p['quantity'] or len(set(p['occurrences']))!=len(p['occurrences']):errors.append('EXPECTED_OCCURRENCE_QUANTITY')
  if p['part_revision'] is not None and not nonempty(p['part_revision']):errors.append('EXPECTED_PART_REV')
 if len({p['position'] for p in expected})!=len(expected):errors.append('DUPLICATE_EXPECTED_POSITION')
 if len({p['designation'] for p in expected})!=len(expected):errors.append('DUPLICATE_EXPECTED_DETAIL_ID')
 occ=[o for p in expected for o in p['occurrences']]; 
 if len(set(occ))!=len(occ):errors.append('REUSED_OCCURRENCE')
 for r in observation['rows']:
  if not fields_equal(r,('position','designation','name','quantity','format','note')):return errors+['OBSERVED_ROW_SCHEMA']
  if not natural(r['position']) or not natural(r['quantity']) or not all(nonempty(r[k]) for k in ('designation','name')) or not all(isinstance(r[k],str) for k in ('format','note')):errors.append('OBSERVED_ROW_VALUES')
 if len({r['position'] for r in observation['rows']})!=len(observation['rows']):errors.append('DUPLICATE_OBSERVED_POSITION')
 if {r['position'] for r in observation['rows']}!={p['position'] for p in expected}:errors.append('DETAIL_POSITION_SET')
 return errors

def check_document(entry,part,row,assembly,blobs,observed_docs):
 """The expected document/revision is independent of observed document metadata."""
 errors=[]
 if entry.get('state') not in ('supplied','release_attested'):return ['UNSUPPORTED_DOCUMENT_STATE']
 if not nonempty(part['part_revision']) or not nonempty(entry.get('document_revision')):errors.append('UNKNOWN_PART_OR_DOCUMENT_REV')
 if entry.get('document_designation')!=part['designation'] or entry.get('document_revision')!=part['part_revision']:errors.append('DOCUMENT_PART_REV_BINDING')
 ds=entry.get('document_sha256')
 if not hashed(ds,blobs):errors.append('DOCUMENT_MISSING_OR_HASH_MISMATCH')
 obs=observed_docs.get(ds,{}) if isinstance(observed_docs,dict) and isinstance(ds,str) else {}
 if not isinstance(obs,dict):obs={}
 if obs.get('designation')!=part['designation'] or obs.get('revision')!=part['part_revision'] or obs.get('document_kind')!='detail_drawing' or obs.get('sha256')!=ds:errors.append('OBSERVED_DOCUMENT_ID_REV_KIND')
 if obs.get('name')!=part['name'] or row['name']!=part['name']:errors.append('DETAIL_NAME_MISMATCH')
 rep=entry.get('representation')
 if obs.get('representation')!=rep:errors.append('REPRESENTATION_NOT_CORROBORATED')
 if entry['state']=='release_attested':
  if not record_matches(entry.get('release_record_sha256'),blobs,scoped_record(entry,part,assembly,'release_attestation',{'document_sha256':ds,'document_revision':entry.get('document_revision'),'state':'release_attested'})):errors.append('RELEASE_ATTESTATION_MISSING_OR_WRONG_REV')
  # A release record is an externally attested record, not signature authentication.
 if row['note'] in PENDING_NOTES- {''}:errors.append('DOCUMENT_CONFLICTS_WITH_PENDING_NOTE')
 if rep=='paper':
  fs=entry.get('sheet_formats')
  if not isinstance(fs,list) or not fs or any(not isinstance(x,str) or paper_fmt(x) not in PAPER for x in fs):errors.append('UNSUPPORTED_OR_MISSING_PAPER_FORMATS')
  elif not isinstance(obs.get('sheet_formats'),list) or [paper_fmt(x) for x in obs['sheet_formats']]!=[paper_fmt(x) for x in fs]:errors.append('OBSERVED_PAPER_FORMATS_MISMATCH')
  else:
   un=sorted(set(paper_fmt(x) for x in fs),key=lambda x:-int(x[1:]))
   if len(un)==1:
    if paper_fmt(row['format'])!=un[0]:errors.append('PAPER_ROW_FORMAT_MISMATCH')
   else:
    # Bounded exact note: no additional free text/zone markers. Others need manual review.
    if row['format']!='*)' or row['note'].replace('A','А')!='*) '+', '.join(un):errors.append('PAPER_MULTIFORMAT_NOTE_MISMATCH')
 elif rep=='electronic':
  if row['format'] not in DASHES:errors.append('ELECTRONIC_FORMAT_MUST_BE_BLANK_OR_DASH')
  if entry.get('sheet_formats') not in (None,[]) or obs.get('sheet_formats') not in (None,[]):errors.append('ELECTRONIC_PAPER_REPRESENTATION_CONFLICT')
 else:errors.append('UNKNOWN_DOCUMENT_REPRESENTATION')
 return errors

def check_bd(entry,part,row,assembly,blobs,observed_docs):
 errors=[]
 if not nonempty(part['part_revision']):errors.append('UNKNOWN_PART_REV_BD')
 if row['format']!='БЧ':errors.append('BD_FORMAT_REQUIRED')
 if entry.get('document_sha256') is not None or entry.get('document_revision') is not None or entry.get('document_designation') is not None:errors.append('BD_CONFLICTS_WITH_DETAIL_DOCUMENT')
 if any(isinstance(v,dict) and v.get('designation')==part['designation'] and v.get('revision')==part['part_revision'] and v.get('document_kind')=='detail_drawing' and hashed(h,blobs) for h,v in observed_docs.items()):errors.append('BD_CONFLICTS_WITH_OBSERVED_DETAIL_DOCUMENT')
 if entry.get('exception_clause') not in BRANCHES:errors.append('BD_EXCEPTION_NOT_VERIFIED')
 facts=entry.get('exception_facts',{})
 if not isinstance(facts,dict):facts={}
 if entry.get('exception_clause')=='6.2а':
  if set(facts)!={'stock_cut_shape_confirmed','without_subsequent_processing'} or any(v is not True for v in facts.values()):errors.append('BD_6_2_A_FACTS_MISSING')
 if entry.get('exception_clause')=='6.2в':
  if set(facts)!={'single_item_production','nonremovable_connection','simple_detail_confirmed','assembly_definition_sufficient'} or any(v is not True for v in facts.values()):errors.append('BD_6_2_V_FACTS_MISSING')
 # Independent authority record ties all facts to the exact assembly drawing/revision.
 if entry.get('assembly_drawing_sha256')!=assembly['drawing_sha256']:errors.append('BD_ASSEMBLY_DRAWING_BINDING')
 m=entry.get('material',{});mass=entry.get('mass',{});data=entry.get('manufacturing_data');addresses=entry.get('assembly_addresses')
 if not isinstance(m,dict):m={}
 if not fields_equal(m,('designation','standard_or_tu','authority_sha256')) or not all(nonempty(m.get(k)) for k in ('designation','standard_or_tu')) or not record_matches(m.get('authority_sha256'),blobs,scoped_record(entry,part,assembly,'material',{'designation':m.get('designation'),'standard_or_tu':m.get('standard_or_tu')})):errors.append('BD_MATERIAL_AUTHORITY_MISSING')
 if not isinstance(mass,dict):mass={}
 mass_valid=fields_equal(mass,('value','unit','authority_sha256')) and mass.get('unit') in ('кг','г','т') and record_matches(mass.get('authority_sha256'),blobs,scoped_record(entry,part,assembly,'mass',{'value':mass.get('value'),'unit':mass.get('unit')}))
 try:
  v=Decimal(mass.get('value',''));mass_valid=mass_valid and v.is_finite() and v>0 and isinstance(mass['value'],str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',mass['value']) is not None
 except (InvalidOperation,TypeError,KeyError):mass_valid=False
 if not mass_valid:errors.append('BD_MASS_AUTHORITY_MISSING')
 if not isinstance(data,list) or not data or not all(nonempty(x) for x in data):errors.append('BD_MANUFACTURING_DATA_MISSING')
 if not isinstance(addresses,dict) or not addresses or any(not nonempty(k) or not isinstance(v,dict) or v.get('drawing_sha256')!=assembly['drawing_sha256'] or not nonempty(v.get('locator')) for k,v in addresses.items()):errors.append('BD_ASSEMBLY_REQUIRED_DATA_UNADDRESSED')
 else:
  # Narrow contract: every needed category is declared as addressed or explicitly
  # not applicable, backed by an independent reviewed source. Do not infer from model.
  required={'geometry','dimensional_requirements','surface_requirements','form_location_requirements','inspection'}
  if set(addresses)!=required:errors.append('BD_ASSEMBLY_DATA_COVERAGE')
  for k,v in addresses.items():
   if k in ('geometry','dimensional_requirements','inspection') and v.get('status')!='addressed':errors.append('BD_REQUIRED_DATA_NOT_ADDRESSED:'+k)
   if v.get('status') not in ('addressed','not_applicable_attested') or not record_matches(v.get('authority_sha256'),blobs,scoped_record(entry,part,assembly,'assembly_data',{'category':k,'drawing_sha256':v.get('drawing_sha256'),'locator':v.get('locator'),'status':v.get('status')})):errors.append('BD_ASSEMBLY_DATA_AUTHORITY')
 if not errors:
  expected_name='; '.join([part['name'],m['designation']+' '+m['standard_or_tu'],*data])
  expected_note=mass['value'].replace('.',',')+' '+mass['unit']
  if row['name']!=expected_name:errors.append('BD_ROW_NAME_MATERIAL_DATA_MISMATCH')
  if row['note']!=expected_note:errors.append('BD_ROW_MASS_MISMATCH')
 return errors

def audit(assembly,expected,observation,registry,blobs,observed_docs=None):
 """Trusted registry and observation metadata are separate caller inputs.
 Bytes and identities are checked; signatures, CAD geometry, exact PDF text extraction and
 completeness of an external authority's judgement are not independently certified.
 """
 result={'schema':'detail-register-gate/1','mode':'bounded_document_traceability_only','rows':[],'context_errors':[],'manufacturing_release_allowed':False,'complete_normative_review':False,'training_normative_positive_allowed':False}
 observed_docs=observed_docs if observed_docs is not None else {}
 try:ce=validate_context(assembly,expected,observation,blobs)
 except (TypeError,KeyError,AttributeError):ce=['MALFORMED_CONTEXT']
 if ce:
  result.update(context_errors=ce,state='BLOCKED_CONTEXT',document_traceability_complete=False);return result
 if not isinstance(registry,list) or any(not isinstance(e,dict) or not nonempty(e.get('designation')) for e in registry):ce.append('REGISTRY_SCHEMA')
 elif len({e['designation'] for e in registry})!=len(registry):ce.append('DUPLICATE_DETAIL_REGISTER_ID')
 elif not {e['designation'] for e in registry}.issubset({p['designation'] for p in expected}):ce.append('UNEXPECTED_REGISTRY_DETAIL')
 if not isinstance(observed_docs,dict):ce.append('DOCUMENT_OBSERVATION_SCHEMA')
 if ce:
  result.update(context_errors=ce,state='BLOCKED_CONTEXT',document_traceability_complete=False);return result
 entries={e['designation']:e for e in registry};obs={r['position']:r for r in observation['rows']}
 for p in expected:
  r=obs[p['position']];e=entries.get(p['designation']);errors=[];state='BLOCKED'
  if r['designation']!=p['designation'] or r['quantity']!=p['quantity']:errors.append('ROW_PART_OR_QUANTITY_MISMATCH')
  if e is None:
   if r['format'] in DASHES and only_pending_note(r['note']) and r['name']==p['name']:
    state='PENDING_DETAIL_NO_DOCUMENT';errors.append('DETAIL_DOCUMENT_NOT_SUPPLIED')
   else:errors.append('ROW_FORMAT_OR_BD_WITHOUT_REGISTRY_AUTHORITY')
  elif not authority_binding(e,p,assembly,blobs):errors.append('DETAIL_AUTHORITY_BINDING')
  elif e.get('state')=='pending':
   if r['format'] not in DASHES or not only_pending_note(r['note']) or r['name']!=p['name']:errors.append('PENDING_ROW_CONTRADICTS_STATE')
   if e.get('document_sha256') is not None:errors.append('PENDING_DOCUMENT_CONFLICT')
   state='PENDING_DETAIL_NO_DOCUMENT';errors.append('DETAIL_DOCUMENT_NOT_SUPPLIED')
  elif e.get('state') in ('supplied','release_attested'):
   try:errors.extend(check_document(e,p,r,assembly,blobs,observed_docs))
   except (TypeError,ValueError,KeyError,AttributeError,InvalidOperation):errors.append('MALFORMED_DETAIL_EVIDENCE')
   state='DOCUMENT_SUPPLIED' if e['state']=='supplied' else 'DOCUMENT_RELEASE_ATTESTED_NOT_AUTHENTICATED'
  elif e.get('state')=='authorized_no_drawing':
   try:errors.extend(check_bd(e,p,r,assembly,blobs,observed_docs))
   except (TypeError,ValueError,KeyError,AttributeError,InvalidOperation):errors.append('MALFORMED_DETAIL_EVIDENCE')
   state='AUTHORIZED_BD_STRUCTURED_ONLY'
  else:errors.append('UNKNOWN_REGISTER_STATE')
  if errors and not (state=='PENDING_DETAIL_NO_DOCUMENT' and errors==['DETAIL_DOCUMENT_NOT_SUPPLIED']):state='BLOCKED'
  result['rows'].append({'position':p['position'],'designation':p['designation'],'part_revision':p['part_revision'],'occurrences':p['occurrences'],'observed_format':r['format'],'observed_note':r['note'],'state':state,'blockers':errors,'manufacturing_release_allowed':False})
 complete=all(not x['blockers'] for x in result['rows'])
 result['document_traceability_complete']=complete;result['state']='TRACEABILITY_COMPLETE_STRUCTURED_ONLY' if complete else 'BLOCKED_OR_PENDING'
 return result
