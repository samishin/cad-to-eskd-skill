"""Independent actual fixed leaf replay, provisional before full registry integration."""
from pathlib import Path
import hashlib,json,sys,tempfile
from new_wave_routes import PROFILES
R=Path(__file__).resolve().parents[1]
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(n,msg):
 if not n:raise ValueError(msg)
import argparse
parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
meta=PROFILES[args.profile];sid=meta['sid'];leaf=R/'examples'/('hlr-'+sid)
need([x.resolve() for x in (args.step,args.pdf,args.passport)]==[leaf/f'SPURV-{sid}.step',leaf/f'SPURV-{sid}.pdf',leaf/'corpus-passport.json'],'exact fixed profile received another set')
for rel,h in meta['files'].items():need(sha(R/rel)==h,'leaf source changed: '+rel)
step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json';p=json.load(open(passport));r=json.load(open(req));report=json.load(open(leaf/'report.json'))
need(p==meta['passport'] and p['manufacturing_release_allowed'] is False and r['manufacturing_release_allowed'] is False and report['manufacturing_release_allowed'] is False,'original source/authority mismatch')
need(sha(leaf/'report.json')==meta['report_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'source hash mismatch')
# All module paths fixed to leaf; root common screens separate.
sys.path[:0]=[str(leaf),str(R/'scripts')];import check,drawing
need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
spec=None;linked=meta['linked_files_observed'];extra={}
if sid in ('0269','0275'):
 solid,geo=check.check_model(step);gs=check.views(solid);e=check.check_pdf(pdf,solid,gs)
elif sid in ('0270','0272','0274','0276','0287'):
 solid,gs,geo=check.check_model(step);e=check.check_pdf(pdf,solid,gs,True)
elif sid=='0271':
 solid,geo=check.check_model(step);gs=check.views(solid);e=check.check_pdf(pdf,solid,gs)
elif sid in ('0273','0278'):
 check.check_requirements(r);solid,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step))
 if sid=='0273':
  e=check.verify_pdf(pdf,gs,front=check.hlr(solid,(0,-1,0),(1,0,0)))
  import rear_audit,surface_audit
  extra['rear']=rear_audit.rear_audit(pdf,gs);extra['surface']=surface_audit.check_surfaces(step)
 else:e=check.verify_pdf(pdf,gs,solid=solid)
elif sid in ('0277','0284'):
 solid,geo=check.check_model(step);e=check.check_pdf(pdf,solid,geo)
elif sid=='0286':
 solid,gs,geo=check.check_model(step);e=check.check_pdf(pdf,solid,gs)
elif sid=='0285':
 solid,geo=check.check_model(step);gs=check.views(solid);e=check.check_pdf(pdf,solid,gs)
elif sid=='0279':
 geo,f,t,cut=drawing.actual(str(step.resolve()),sha(step));e=check.check_pdf(pdf,geo,f,t,cut)
elif sid=='0288':
 raw=leaf/'RAW-0288.step';comparison=leaf/'comparison.pdf';f,rw,geo=check.check_model(step,raw);fg=drawing.actual(str(step.resolve()),sha(step));rg=drawing.actual(str(raw.resolve()),sha(raw));e=check.check_pdf(pdf,fg);extra['comparison']=check.check_appendix(comparison,f,rw,fg,rg,fin_path=step,raw_path=raw)
elif sid in ('0280','0281','0282','0283'):
 a,d,geo=check.check_model(step);sp,cp,op=[leaf/n for n in ('specification.pdf','specification.csv','occurrences.csv')]
 if sid=='0282':gs=check.views(a,d);e=check.check_pdf(pdf,a,d,geo,gs)
 else:e=check.check_pdf(pdf,a,d,geo)
 if sid=='0280':spec=check.check_spec(sp);check.check_csv(cp);check.check_csv(op,True)
 elif sid=='0283':spec=check.check_spec(sp,cp,op)
 else:spec=check.check_spec(sp,cp,op,geo)
else:raise ValueError('missing dispatch '+sid)
with tempfile.TemporaryDirectory() as td:
 q=Path(td)/'repeat.pdf';drawing.render(step,q);need(sha(q)==sha(pdf),'PDF exact replay failed')
 if linked and sid!='0288':
  for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:q=Path(td)/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
 if sid=='0288':
  q=Path(td)/'comparison.pdf';drawing.appendix(step,leaf/'RAW-0288.step',q);need(sha(q)==linked['comparison.pdf'] and sha(leaf/'RAW-0288.step')==linked['RAW-0288.step'],'exact comparison/RAW replay')
# Independent common gate must use explicitly reviewed paper mode; never infer or widen default.
from pdf_form1_aux_gate import review
full=r.get('drawing_designation',r['designation']);need(full in (r['designation'],r['designation']+' СБ'),'ambiguous full designation');aux=review(pdf,full,required=True,field26_width_mode='paper_06' if sid in ('0273','0278','0288') else 'digital');need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
# Actual common separate A4 Form2 geometry, visible content from explicit requirements.
if linked and sid!='0288':
 import fitz
 from shared_spec_form2 import check_form2
 with fitz.open(leaf/'specification.pdf') as doc:
  need(len(doc)==1,'A4 spec page');name=r['name'];extra['form2_shared']=check_form2(doc[0],r['designation'],name+' Спецификация')
# Validate stored report/glyph evidence hash if declared; independently re-check selected physical PDF.
for key,name in [('report_sha256','report.json'),('glyph_audit_sha256','glyph-audit.json'),('rear_audit_sha256','rear-audit.json'),('surface_audit_sha256','surface-audit.json'),('bom_address_audit_sha256','bom-address-audit.json')]:
 if key in p:need(sha(leaf/name)==p[key],'declared proof hash mismatch')
# Exact original linked assets; separate scope for prebind passports lacking common map.
prebind=bool(linked) and 'linked_sha256' not in p
if linked and not prebind:need(p['linked_sha256']==linked,'linked authority differs')
need(not prebind,'linked passport prebind is not a registered result')
print(json.dumps({'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'new_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'specification':spec,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':bool(linked),'linked_sha256':linked,'historical_report_sha256':sha(leaf/'report.json'),'manufacturing_release_allowed':False},'manufacturing_release_allowed':False},ensure_ascii=False,allow_nan=False))
