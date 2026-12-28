"""Deterministic structured fixtures + actual immutable 0324 observations, no CAD."""
import copy,json
from pathlib import Path
from detail_register_gate import audit,sha,scoped_record
from fixture_0324 import load_fixture
ROOT=Path(__file__).parent
def put(b,val):
 raw=json.dumps(val,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode() if not isinstance(val,bytes) else val
 h=sha(raw);b[h]=raw;return h
def seal(e,b):
 e['authority_sha256']=put(b,{k:v for k,v in e.items() if k!='authority_sha256'})
def context():
 b={};A={'designation':'EDU.CIV.001','revision':'02','step_sha256':put(b,b'educational synthetic step identity placeholder'), 'drawing_sha256':put(b,b'educational synthetic assembly drawing identity placeholder'), 'requirements_sha256':put(b,b'educational synthetic requirements identity placeholder'),'specification_sha256':put(b,b'educational synthetic spec identity placeholder')}
 p={'position':1,'designation':'EDU.CIV.001.001','name':'Планка','quantity':1,'occurrences':['XCAF_EDU_1'],'part_revision':'03'}
 r={'position':1,'designation':p['designation'],'name':p['name'],'quantity':1,'format':'','note':''}
 obs={'assembly_designation':A['designation'],'assembly_revision':A['revision'],'specification_sha256':A['specification_sha256'],'rows':[r]}
 e={'designation':p['designation'],'part_revision':p['part_revision'],'occurrences':p['occurrences'][:],'assembly_designation':A['designation'],'assembly_revision':A['revision'],'assembly_step_sha256':A['step_sha256']}
 return A,[p],obs,[e],b,{}
def doc(rep='paper',formats=None,state='supplied'):
 A,pp,o,ee,b,d=context();p=pp[0];r=o['rows'][0];e=ee[0]
 if formats is None:formats=['А3'] if rep=='paper' else None
 ds=put(b,b'educational synthetic supplied detail document bytes; not a real drawing')
 e.update(state=state,representation=rep,document_designation=p['designation'],document_revision=p['part_revision'],document_sha256=ds,sheet_formats=formats)
 d[ds]={'sha256':ds,'designation':p['designation'],'revision':p['part_revision'],'document_kind':'detail_drawing','name':p['name'],'representation':rep,'sheet_formats':formats}
 if rep=='paper':
  un=sorted(set(formats),key=lambda x:-int(x[1:]));r['format']=un[0] if len(un)==1 else '*)'
  if len(un)>1:r['note']='*) '+', '.join(un)
 else:r['format']=''
 if state=='release_attested':
  e['release_record_sha256']=put(b,scoped_record(e,p,A,'release_attestation',{'document_sha256':ds,'document_revision':p['part_revision'],'state':'release_attested'}))
 seal(e,b);return A,pp,o,ee,b,d
def bd(clause='6.2а'):
 A,pp,o,ee,b,d=context();p=pp[0];r=o['rows'][0];e=ee[0]
 e.update(state='authorized_no_drawing',exception_clause=clause,assembly_drawing_sha256=A['drawing_sha256'],manufacturing_data=['Размеры и контроль по указанным адресам учебного документа'])
 e['exception_facts']={'stock_cut_shape_confirmed':True,'without_subsequent_processing':True} if clause=='6.2а' else {'single_item_production':True,'nonremovable_connection':True,'simple_detail_confirmed':True,'assembly_definition_sufficient':True}
 m={'designation':'Условный учебный материал М1','standard_or_tu':'Учебное условие У1'};m['authority_sha256']=put(b,scoped_record(e,p,A,'material',m));e['material']=m
 mass={'value':'0.125','unit':'кг'};mass['authority_sha256']=put(b,scoped_record(e,p,A,'mass',mass));e['mass']=mass
 aa={}
 for i,k in enumerate(('geometry','dimensional_requirements','surface_requirements','form_location_requirements','inspection'),1):
  v={'drawing_sha256':A['drawing_sha256'],'locator':'учебный адрес '+str(i),'status':'addressed' if k in ('geometry','dimensional_requirements','inspection') else 'not_applicable_attested'}
  v['authority_sha256']=put(b,scoped_record(e,p,A,'assembly_data',{'category':k,**v}));aa[k]=v
 e['assembly_addresses']=aa;r['format']='БЧ';r['name']='; '.join([p['name'],m['designation']+' '+m['standard_or_tu'],*e['manufacturing_data']]);r['note']='0,125 кг'
 seal(e,b);return A,pp,o,ee,b,d
def actual():return load_fixture()
def pending():
 A,pp,o,ee,b,d=context();e=ee[0];e.update(state='pending');o['rows'][0]['note']='Не выпущ.';seal(e,b);return A,pp,o,ee,b,d
def execf(f):return audit(*f)
def mutate(f,func,reseal=False):
 g=copy.deepcopy(f);A,p,o,e,b,d=g;func(A,p,o['rows'][0],e,b,d,o)
 if reseal and e:seal(e[0],b)
 return g
def row_change(key,val):return lambda A,p,r,e,b,d,o:r.__setitem__(key,val)
def ent_change(key,val):return lambda A,p,r,e,b,d,o:e[0].__setitem__(key,val)
def obs_change(key,val):return lambda A,p,r,e,b,d,o:next(iter(d.values())).__setitem__(key,val)
def nested(key,sub,v):return lambda A,p,r,e,b,d,o:e[0][key].__setitem__(sub,v)
def run():
 positives={};negatives={}
 def pos(n,f,state):
  v=execf(f);assert v['document_traceability_complete'] and v['rows'][0]['state']==state,(n,v)
  assert not v['manufacturing_release_allowed'] and not v['training_normative_positive_allowed'];positives[n]=state
 def neg(n,f,code):
  v=execf(f);codes=v['context_errors']+[k for r in v['rows'] for k in r['blockers']]
  assert not v['document_traceability_complete'] and code in codes and not v['manufacturing_release_allowed'],(n,code,v)
  negatives[n]=codes
 def check_pending(n,f,count):
  v=execf(f);assert len(v['rows'])==count and all(x['state']=='PENDING_DETAIL_NO_DOCUMENT' for x in v['rows']) and not v['document_traceability_complete'];positives[n]={'state':'PENDING_DETAIL_NO_DOCUMENT','row_count':count}
 check_pending('actual_0324_pending',actual(),4);check_pending('explicit_pending_register',pending(),1)
 pos('structured_paper_A3',doc(),'DOCUMENT_SUPPLIED')
 pos('structured_paper_repeated_format',doc(formats=['А3','А3']),'DOCUMENT_SUPPLIED')
 pos('structured_paper_multi_format',doc(formats=['А3','А4','А2']),'DOCUMENT_SUPPLIED')
 pos('structured_electronic_blank',doc('electronic'),'DOCUMENT_SUPPLIED')
 pos('structured_electronic_dash',mutate(doc('electronic'),row_change('format','—')),'DOCUMENT_SUPPLIED')
 pos('structured_release_attested',doc(state='release_attested'),'DOCUMENT_RELEASE_ATTESTED_NOT_AUTHENTICATED')
 pos('structured_authorized_BD_6_2_a',bd(),'AUTHORIZED_BD_STRUCTURED_ONLY')
 pos('structured_authorized_BD_6_2_v',bd('6.2в'),'AUTHORIZED_BD_STRUCTURED_ONLY')
 # Actual source-derived pending rows are not electronic and never authorized БЧ.
 neg('actual_0324_fictitious_BD',mutate(actual(),row_change('format','БЧ')),'ROW_FORMAT_OR_BD_WITHOUT_REGISTRY_AUTHORITY')
 neg('actual_0324_fake_A3',mutate(actual(),row_change('format','А3')),'ROW_FORMAT_OR_BD_WITHOUT_REGISTRY_AUTHORITY')
 neg('actual_0324_wrong_row_id',mutate(actual(),row_change('designation','СПУРВ.0324.002')),'ROW_PART_OR_QUANTITY_MISMATCH')
 neg('actual_0324_wrong_quantity',mutate(actual(),row_change('quantity',2)),'ROW_PART_OR_QUANTITY_MISMATCH')
 neg('actual_0324_stale_spec_sha',mutate(actual(),lambda A,p,r,e,b,d,o:o.__setitem__('specification_sha256','0'*64)),'SPEC_ASSEMBLY_REV_BINDING')
 neg('actual_0324_wrong_assembly_rev',mutate(actual(),lambda A,p,r,e,b,d,o:o.__setitem__('assembly_revision','99')),'SPEC_ASSEMBLY_REV_BINDING')
 neg('actual_0324_wrong_occurrence_count',mutate(actual(),lambda A,p,r,e,b,d,o:p[0]['occurrences'].append('P2_WRAP')),'EXPECTED_OCCURRENCE_QUANTITY')
 neg('actual_0324_duplicated_position',mutate(actual(),lambda A,p,r,e,b,d,o:o['rows'].append(copy.deepcopy(r))),'DUPLICATE_OBSERVED_POSITION')
 neg('actual_0324_missing_row',mutate(actual(),lambda A,p,r,e,b,d,o:o['rows'].pop()),'DETAIL_POSITION_SET')
 neg('actual_0324_wrong_required_artifact',mutate(actual(),lambda A,p,r,e,b,d,o:b.__setitem__(A['drawing_sha256'],b'bad')),'ASSEMBLY_HASH:drawing_sha256')
 neg('pending_fake_BD',mutate(pending(),row_change('format','БЧ')),'PENDING_ROW_CONTRADICTS_STATE')
 neg('pending_fake_electronic_attestation',mutate(pending(),ent_change('state','supplied'),True),'UNKNOWN_PART_OR_DOCUMENT_REV')
 neg('paper_blank',mutate(doc(),row_change('format','')),'PAPER_ROW_FORMAT_MISMATCH')
 neg('paper_wrong_format',mutate(doc(),row_change('format','А2')),'PAPER_ROW_FORMAT_MISMATCH')
 neg('paper_fictitious_BD',mutate(doc(),row_change('format','БЧ')),'PAPER_ROW_FORMAT_MISMATCH')
 neg('paper_multi_bad_sort',mutate(doc(formats=['А3','А4']),row_change('note','*) А3, А4')),'PAPER_MULTIFORMAT_NOTE_MISMATCH')
 neg('paper_multi_missing_marker',mutate(doc(formats=['А3','А4']),row_change('format','А3')),'PAPER_MULTIFORMAT_NOTE_MISMATCH')
 neg('unsupported_derived_format',mutate(doc(),ent_change('sheet_formats',['А4×3']),True),'UNSUPPORTED_OR_MISSING_PAPER_FORMATS')
 neg('observed_paper_wrong_format',mutate(doc(),obs_change('sheet_formats',['А2'])),'OBSERVED_PAPER_FORMATS_MISMATCH')
 neg('electronic_fictitious_A4',mutate(doc('electronic'),row_change('format','А4')),'ELECTRONIC_FORMAT_MUST_BE_BLANK_OR_DASH')
 neg('electronic_pending_note',mutate(doc('electronic'),row_change('note','Не выпущ.')),'DOCUMENT_CONFLICTS_WITH_PENDING_NOTE')
 neg('electronic_wrong_representation',mutate(doc('electronic'),obs_change('representation','paper')),'REPRESENTATION_NOT_CORROBORATED')
 neg('electronic_fake_pdf_fallback',mutate(doc('electronic'),obs_change('sheet_formats',['А4'])),'ELECTRONIC_PAPER_REPRESENTATION_CONFLICT')
 neg('document_wrong_revision',mutate(doc(),ent_change('document_revision','04'),True),'DOCUMENT_PART_REV_BINDING')
 neg('document_wrong_designation',mutate(doc(),ent_change('document_designation','EDU.CIV.999'),True),'DOCUMENT_PART_REV_BINDING')
 neg('document_observed_wrong_revision',mutate(doc(),obs_change('revision','04')),'OBSERVED_DOCUMENT_ID_REV_KIND')
 neg('document_observed_wrong_kind',mutate(doc(),obs_change('document_kind','step_model')),'OBSERVED_DOCUMENT_ID_REV_KIND')
 neg('document_observed_wrong_name',mutate(doc(),obs_change('name','Другой')),'DETAIL_NAME_MISMATCH')
 neg('document_missing_bytes',mutate(doc(),lambda A,p,r,e,b,d,o:b.pop(e[0]['document_sha256'])),'DOCUMENT_MISSING_OR_HASH_MISMATCH')
 neg('document_wrong_bytes',mutate(doc(),lambda A,p,r,e,b,d,o:b.__setitem__(e[0]['document_sha256'],b'not same')),'DOCUMENT_MISSING_OR_HASH_MISMATCH')
 neg('document_missing_observation',mutate(doc(),lambda A,p,r,e,b,d,o:d.clear()),'OBSERVED_DOCUMENT_ID_REV_KIND')
 neg('authority_changed_without_digest',mutate(doc(),ent_change('representation','electronic')),'DETAIL_AUTHORITY_BINDING')
 neg('authority_wrong_assembly',mutate(doc(),ent_change('assembly_revision','03'),True),'DETAIL_AUTHORITY_BINDING')
 neg('authority_wrong_occurrence',mutate(doc(),ent_change('occurrences',['other']),True),'DETAIL_AUTHORITY_BINDING')
 neg('authority_wrong_part_revision',mutate(doc(),ent_change('part_revision','02'),True),'DETAIL_AUTHORITY_BINDING')
 neg('release_missing_attestation',mutate(doc(state='release_attested'),ent_change('release_record_sha256','0'*64),True),'RELEASE_ATTESTATION_MISSING_OR_WRONG_REV')
 neg('release_wrong_doc_record',mutate(doc(state='release_attested'),lambda A,p,r,e,b,d,o:e[0].__setitem__('release_record_sha256',put(b,scoped_record(e[0],p[0],A,'release_attestation',{'document_sha256':'0'*64,'document_revision':'03','state':'release_attested'}))),True),'RELEASE_ATTESTATION_MISSING_OR_WRONG_REV')
 neg('unknown_register_state',mutate(doc(),ent_change('state','magically_approved'),True),'UNKNOWN_REGISTER_STATE')
 neg('duplicate_registry',mutate(doc(),lambda A,p,r,e,b,d,o:e.append(copy.deepcopy(e[0]))),'DUPLICATE_DETAIL_REGISTER_ID')
 neg('unexpected_registry',mutate(doc(),lambda A,p,r,e,b,d,o:e.append({'designation':'other'})),'UNEXPECTED_REGISTRY_DETAIL')
 neg('BD_fake_latin_format',mutate(bd(),row_change('format','BC')),'BD_FORMAT_REQUIRED')
 neg('BD_unknown_exception',mutate(bd(),ent_change('exception_clause','6.2д'),True),'BD_EXCEPTION_NOT_VERIFIED')
 neg('BD_stock_processing_missing',mutate(bd(),nested('exception_facts','without_subsequent_processing',False),True),'BD_6_2_A_FACTS_MISSING')
 neg('BD_series_nonremovable',mutate(bd('6.2в'),nested('exception_facts','single_item_production',False),True),'BD_6_2_V_FACTS_MISSING')
 neg('BD_no_material',mutate(bd(),ent_change('material',None),True),'BD_MATERIAL_AUTHORITY_MISSING')
 neg('BD_material_wrong_authority',mutate(bd(),nested('material','designation','invented'),True),'BD_MATERIAL_AUTHORITY_MISSING')
 neg('BD_mass_missing',mutate(bd(),ent_change('mass',None),True),'BD_MASS_AUTHORITY_MISSING')
 neg('BD_mass_zero',mutate(bd(),nested('mass','value','0'),True),'BD_MASS_AUTHORITY_MISSING')
 neg('BD_mass_nan',mutate(bd(),nested('mass','value','NaN'),True),'BD_MASS_AUTHORITY_MISSING')
 neg('BD_mass_wrong_unit',mutate(bd(),nested('mass','unit','lb'),True),'BD_MASS_AUTHORITY_MISSING')
 neg('BD_name_missing_material',mutate(bd(),row_change('name','Планка')),'BD_ROW_NAME_MATERIAL_DATA_MISMATCH')
 neg('BD_mass_row_wrong',mutate(bd(),row_change('note','0,126 кг')),'BD_ROW_MASS_MISMATCH')
 neg('BD_mass_row_blank',mutate(bd(),row_change('note','')),'BD_ROW_MASS_MISMATCH')
 neg('BD_manufacturing_data_empty',mutate(bd(),ent_change('manufacturing_data',[]),True),'BD_MANUFACTURING_DATA_MISSING')
 neg('BD_no_addresses',mutate(bd(),ent_change('assembly_addresses',{}),True),'BD_ASSEMBLY_REQUIRED_DATA_UNADDRESSED')
 neg('BD_wrong_assembly_pdf',mutate(bd(),ent_change('assembly_drawing_sha256','0'*64),True),'BD_ASSEMBLY_DRAWING_BINDING')
 neg('BD_missing_inspection_category',mutate(bd(),lambda A,p,r,e,b,d,o:e[0]['assembly_addresses'].pop('inspection'),True),'BD_ASSEMBLY_DATA_COVERAGE')
 neg('BD_wrong_address_authority',mutate(bd(),lambda A,p,r,e,b,d,o:e[0]['assembly_addresses']['geometry'].__setitem__('authority_sha256','0'*64),True),'BD_ASSEMBLY_DATA_AUTHORITY')
 def na(A,p,r,e,b,d,o):
  v=e[0]['assembly_addresses']['geometry'];v['status']='not_applicable_attested';v['authority_sha256']=put(b,scoped_record(e[0],p[0],A,'assembly_data',{'category':'geometry',**{k:x for k,x in v.items() if k!='authority_sha256'}}))
 neg('BD_geometry_cannot_be_NA',mutate(bd(),na,True),'BD_REQUIRED_DATA_NOT_ADDRESSED:geometry')
 neg('BD_conflicting_document_record',mutate(bd(),ent_change('document_sha256','0'*64),True),'BD_CONFLICTS_WITH_DETAIL_DOCUMENT')
 def conflicting(A,p,r,e,b,d,o):
  h=put(b,b'synthetic detail document conflict');d[h]={'designation':p[0]['designation'],'revision':p[0]['part_revision'],'document_kind':'detail_drawing'}
 neg('BD_conflicting_actual_observed_doc',mutate(bd(),conflicting),'BD_CONFLICTS_WITH_OBSERVED_DETAIL_DOCUMENT')
 def fake_electronic_actual(A,p,r,e,b,d,o):
  ds=put(b,b'fake electronic record')
  e.append({'designation':p[0]['designation'],'part_revision':None,'occurrences':p[0]['occurrences'],'assembly_designation':A['designation'],'assembly_revision':A['revision'],'assembly_step_sha256':A['step_sha256'],'state':'supplied','representation':'electronic','document_designation':p[0]['designation'],'document_revision':None,'document_sha256':ds,'sheet_formats':None})
  d[ds]={'sha256':ds,'designation':p[0]['designation'],'revision':None,'document_kind':'detail_drawing','name':p[0]['name'],'representation':'electronic','sheet_formats':None}
  seal(e[0],b)
 neg('actual_0324_fake_electronic_registry',mutate(actual(),fake_electronic_actual),'UNKNOWN_PART_OR_DOCUMENT_REV')
 neg('BD_malformed_clause_list',mutate(bd(),ent_change('exception_clause',[]),True),'MALFORMED_DETAIL_EVIDENCE')
 neg('malformed_expected_parts',mutate(doc(),lambda A,p,r,e,b,d,o:p.append({'position':[]})),'EXPECTED_PART_SCHEMA')
 def duplicate_auth(A,p,r,e,b,d,o):
  v={k:x for k,x in e[0].items() if k!='authority_sha256'};raw=json.dumps(v,ensure_ascii=False,sort_keys=True).encode();raw=b'{"state":"supplied",'+raw[1:];e[0]['authority_sha256']=put(b,raw)
 neg('duplicate_authority_json_field',mutate(doc(),duplicate_auth),'DETAIL_AUTHORITY_BINDING')
 neg('BD_numeric_boolean_not_authority',mutate(bd(),nested('exception_facts','without_subsequent_processing',1),True),'BD_6_2_A_FACTS_MISSING')
 report={'schema':'detail-register-gate-tests/1','positive_cases':positives,'negative_cases':negatives,'positive_count':len(positives),'negative_count':len(negatives),'actual_pending_rows':4,'synthetic_document_cases_are_not_real_KD':True,'manufacturing_release_allowed':False}
 (ROOT/'test-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('PASS',len(positives),len(negatives),flush=True)
if __name__=='__main__':run()
