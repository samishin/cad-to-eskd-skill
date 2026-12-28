"""Independent actual leaf replay, provisional before full registry integration."""
from pathlib import Path
import hashlib,json,sys,tempfile
from third_wave_routes import PROFILES
R=Path(__file__).resolve().parents[1];sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(n,msg):
 if not n:raise ValueError(msg)
import argparse
parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
meta=PROFILES[args.profile];sid=meta['sid'];leaf=R/'examples'/('hlr-'+sid)
need([x.resolve() for x in (args.step,args.pdf,args.passport)]==[leaf/f'SPURV-{sid}.step',leaf/f'SPURV-{sid}.pdf',leaf/'corpus-passport.json'],'exact fixed profile received another set')
for rel,h in meta['files'].items():need(sha(R/rel)==h,'source file changed: '+rel)
step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json';p=json.load(open(passport));r=json.load(open(req));report=json.load(open(leaf/'report.json'))
need(p==meta['passport'] and p['manufacturing_release_allowed'] is False and report['manufacturing_release_allowed'] is False,'original source/authority mismatch')
need(r['manufacturing_release_allowed'] is False and r['designation']==p['designation'] and r['revision']==p['revision'],'structured raw authority mismatch')
need(sha(leaf/'report.json')==meta['report_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'source hash mismatch')
sys.path[:0]=[str(leaf),str(R/'scripts')];import check,drawing
need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
extra={};linked=meta['linked_files_observed'];need(not linked or sid in ('0302','0303','0304') and linked==p['linked_sha256'],'exact linked scope mismatch')
if sid in ('0289','0296','0300'):
 solid,geo=check.check_model(step);e=check.check_pdf(pdf,solid,geo)
 import physical_audit
 extra['physical']=physical_audit.inspect(pdf)
 if sid=='0289':
  import axis_audit
  extra['axis']=axis_audit.inspect(pdf)
 geo.pop('actual_views',None)
elif sid in ('0290','0292','0297','0299','0306'):
 solid,geo=check.check_model(step);gs=check.views(solid);e=check.check_pdf(pdf,solid,gs)
elif sid in ('0291','0295','0305'):
 solid,gs,geo=check.check_model(step);e=check.check_pdf(pdf,solid,gs,True)
elif sid in ('0293','0298'):
 solid,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs)
 import address_audit
 extra['address']=address_audit.audit(step)
 fresh=check.review_layer_pair(pdf,pdf);need(not fresh['overlap_cases'],'fresh glyph overlap');extra['glyph']=fresh
 if sid=='0298':
  import tangent_audit
  extra['tangent']=tangent_audit.audit(step)
elif sid=='0301':
 solid,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs,heavy=True)
 import address_audit,view_arrow_audit
 extra['address']=address_audit.audit(step);extra['view_arrow']=view_arrow_audit.audit(pdf)
 fresh=check.review_layer_pair(pdf,pdf);need(not fresh['overlap_cases'],'fresh glyph overlap');extra['glyph']=fresh
elif sid=='0307':
 solid,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs,heavy=True)
 import address_audit,axis_audit,projection_audit,transition_audit,elbow_audit,section_negative_audit
 extra['address']=address_audit.audit(step);extra['axis']=axis_audit.audit(pdf);extra['projection']=projection_audit.audit(step);extra['transition']=transition_audit.audit(step);extra['elbow']=elbow_audit.audit(step);extra['section_negatives']=section_negative_audit.audit(step)
 fresh=check.review_layer_pair(pdf,pdf);need(not fresh['overlap_cases'],'fresh glyph overlap');extra['glyph']=fresh
elif sid=='0308':
 solid,gs,geo=check.check_model(step);e=check.check_pdf(pdf,solid,gs)
 fresh=check.review_layer_pair(pdf,pdf);need(not fresh['overlap_cases'],'fresh glyph overlap');extra['glyph']=fresh
elif sid=='0294':
 solid,gs,geo=check.model(step);e=check.pdfcheck(pdf,solid,gs)
 fresh=check.review_layer_pair(pdf,pdf);need(not fresh['overlap_cases'],'fresh glyph overlap');extra['glyph']=fresh
elif sid in ('0302','0304'):
 a,d,geo=check.check_model(step);e=check.check_pdf(pdf,a,d,geo);sp=leaf/'specification.pdf'
 extra['specification']=check.check_spec(sp);check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True)
 import physical_audit
 extra['physical']=physical_audit.inspect(pdf);geo.pop('actual_views',None)
 import fitz
 from shared_spec_form2 import check_form2
 with fitz.open(sp) as doc:extra['form2_shared']=check_form2(doc[0],p['designation'],r['name']+' Спецификация')
elif sid=='0303':
 a,d,gs,geo=check.check_model(step);e=check.check_pdf(pdf,d,gs);extra['specifications']={};extra['form2_shared']={};extra['glyph']={}
 import fitz
 from shared_spec_form2 import check_form2
 for w,suff in [('root',''),('A','-A'),('B','-B')]:
  name=f'specification{suff}.pdf';sp=leaf/name;cp=sp.with_suffix('.csv');extra['specifications'][w]=check.check_spec(sp,cp,w)
  ident=r if w=='root' else r['subassemblies'][w]
  with fitz.open(sp) as doc:extra['form2_shared'][w]={'document_designation':ident['designation'],'evidence':check_form2(doc[0],ident['designation'],ident['name']+' Спецификация')}
  glyph=check.review_layer_pair(sp,sp);need(not glyph['overlap_cases'],'fresh spec glyph overlap '+w);extra['glyph'][w]=glyph
 extra['occurrences']=check.check_occ(leaf/'occurrences.csv');glyph=check.review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'fresh assembly glyph overlap');extra['glyph']['assembly']=glyph
else:raise ValueError('missing dispatch '+sid)
with tempfile.TemporaryDirectory() as td:
 q=Path(td)/'repeat.pdf';drawing.render(step,q);need(sha(q)==sha(pdf),'PDF exact replay failed')
 if sid=='0303':
  for w,suff in [('root',''),('A','-A'),('B','-B')]:
   n=f'specification{suff}.pdf';q=Path(td)/n;drawing.specification(q,w);need(sha(q)==linked[n],'exact linked replay '+n)
   n=f'specification{suff}.csv';q=Path(td)/n;(drawing.spec_csv(q) if w=='root' else drawing.child_csv(q,w));need(sha(q)==linked[n],'exact linked replay '+n)
  q=Path(td)/'occurrences.csv';drawing.occurrences_csv(q);need(sha(q)==linked['occurrences.csv'],'exact occurrence replay')
 elif linked:
  for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:q=Path(td)/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
from pdf_form1_aux_gate import review
full=r.get('drawing_designation',p.get('drawing_designation',p['designation']));need(full in (p['designation'],p['designation']+' СБ'),'full designation authority')
if sid in ('0301','0307'):
 aux=review(pdf,full,required=True,field26_width_mode='paper_06',paper_format_mode='a0_paper06')
else:aux=review(pdf,full,required=True,field26_width_mode='paper_06' if sid in ('0293','0298') else 'digital')
need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
for key,name in [('report_sha256','report.json'),('glyph_audit_sha256','glyph-audit.json'),('address_audit_sha256','address-audit.json'),('tangent_audit_sha256','tangent-audit.json'),('corner_negative_audit_sha256','corner-negatives.json'),('view_arrow_audit_sha256','view-arrow-audit.json'),('elbow_audit_sha256','elbow-audit.json'),('projection_audit_sha256','projection-audit.json'),('transition_audit_sha256','transition-audit.json'),('axis_audit_sha256','axis-audit.json'),('section_negative_audit_sha256','section-negatives.json')]:
 if key in p:need(sha(leaf/name)==p[key],'declared proof hash mismatch')
print(json.dumps({'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'third_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':bool(linked),'linked_sha256':linked,'historical_report_sha256':sha(leaf/'report.json'),'historical_report_negative_count':meta['negative_count_observed'],'additional_physical_negative_counts':meta['additional_physical_negative_counts'],'manufacturing_release_allowed':False},'manufacturing_release_allowed':False},ensure_ascii=False,allow_nan=False))
