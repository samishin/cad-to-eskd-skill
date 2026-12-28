"""Actual fixed recovered CAD/PDF pair acceptance, independent of stored positives.
Explicitly scoped to the 20 new educational fixtures. No production authorization.
"""
from pathlib import Path
import argparse,hashlib,json,sys,tempfile,csv
from recovered_profile_routes import PROFILES
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def read(p):return json.loads(Path(p).read_text())
def body(root,profile,step,pdf,passport,*,prebind=False):
 meta=PROFILES[profile];sid=meta['sid'];folder=(root/'examples'/('hlr-'+sid)).resolve()
 step,pdf,passport=[p.resolve() for p in (step,pdf,passport)]
 need([step,pdf,passport]==[folder/('SPURV-'+sid+'.step'),folder/('SPURV-'+sid+'.pdf'),folder/'corpus-passport.json'],'fixed recovered profile received another set')
 req=folder/'requirements.json';r=read(req);p=read(passport);report=read(folder/'report.json')
 need(r['designation']=='СПУРВ.'+sid and r['revision']==meta['revision'] and r['manufacturing_release_allowed'] is False,'raw authority mismatch')
 need(report['manufacturing_release_allowed'] is False and sha(folder/'report.json')==meta['report_sha256'],'exact current recovered evidence mismatch')
 neg=report.get('negative_count',len(report.get('mutations_rejected',report.get('negatives',[]))))
 need(neg==meta['negative_count'],'historical recovered negative count mismatch')
 blockers=p.get('release_blockers');need(isinstance(blockers,list) and blockers and all(isinstance(s,str) and s.strip() for s in blockers),'missing release blockers')
 expected={'designation':'СПУРВ.'+sid,'revision':r['revision'],'profile':profile,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'profile_requirements_sha256':sha(req),'manufacturing_release_allowed':False,'release_blockers':blockers}
 linked={n:sha(folder/n) for n in meta['linked_sha256']};need(linked==meta['linked_sha256'],'linked original assets differ')
 need(prebind is False or sid=='0265','prebind restricted to 0265')
 if sid=='0265':
  # Preserve original independent PDF hash while adding complete linked
  # provenance only after a separate prebind actual replay. Strict default
  # rejects old passport missing CSV/occurrence binding.
  expected['specification_sha256']=linked['specification.pdf']
  if not prebind:expected['linked_sha256']=linked
  else:need(sha(passport)==meta['passport_sha256_original'],'0265 prebind requires exact original durable passport')
 elif linked:expected['linked_sha256']=linked
 if sid in ('0249','0253','0266'):
  expected['report_sha256']=sha(folder/'report.json');expected['glyph_audit_sha256']=sha(folder/'glyph-audit.json')
  glyph=read(folder/'glyph-audit.json')
  if sid=='0249':
   need(report['pdf_sha256']==sha(pdf) and report['glyph_audit_sha256']==sha(folder/'glyph-audit.json') and not glyph['overlap_cases'],'current parent report glyph/PDF chain mismatch')
  if sid=='0253':
   need(glyph['pdf_sha256']==sha(pdf) and not glyph['overlap_cases'],'current glyph/PDF binding mismatch')
  if sid=='0266':
   need(set(glyph)=={pdf.name,'specification.pdf'} and all(not v['overlap_cases'] and v['pdf_sha256']==sha(folder/n) for n,v in glyph.items()),'assembly/spec stored glyph mismatch')
 from terminal_transition_gate import BINDINGS,validate as validate_terminal
 if sid in BINDINGS:expected=validate_terminal(root,sid,expected)
 need(p==expected,'recovered passport exact authority/link schema mismatch')
 # Strictly isolate installed leaf code. The verifier is always executed as
 # a subprocess (one profile per process), never import untrusted registry paths.
 sys.path.insert(0,str(folder));import check,drawing
 need(Path(check.__file__).resolve()==folder/'check.py' and Path(drawing.__file__).resolve()==folder/'drawing.py','wrong leaf checker/renderer')
 spec=None
 if sid in ('0249','0253'):
  if sid=='0249':check.check_requirements(r)
  solid,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs)
  fresh=check.review_layer_pair(pdf,pdf);need(not fresh['overlap_cases'],'fresh leaf glyph overlap');need(fresh['all_text_runs']==glyph['all_text_runs'],'fresh glyph count differs')
 elif sid in ('0250','0252','0259','0263'):
  solid,gs,geo=check.check_model(step);e=check.check_pdf(pdf,solid,gs,True)
 elif sid in ('0251','0256','0260','0254','0255','0257','0258','0261','0262','0264'):
  solid,geo=check.check_model(step);gs=check.views(solid);e=check.check_pdf(pdf,solid,gs)
 elif sid=='0265':
  d,gs,geo=check.check_model(step);e=check.check_pdf(pdf,d,gs,True);sp=folder/'specification.pdf'
  spec=check.spec_check(sp,True)
  with (folder/'specification.csv').open(encoding='utf-8-sig',newline='') as f:
   rows=list(csv.DictReader(f,delimiter=';'))
   need([(int(v['Поз.']),v['Обозначение'],int(v['Кол.'])) for v in rows]==[(v['position'],v['designation'],v['quantity']) for v in r['parts']],'0265 CSV quantity/designation mismatch')
  with (folder/'occurrences.csv').open(encoding='utf-8-sig',newline='') as f:
   rows=list(csv.DictReader(f,delimiter=';'));need(len(rows)==len(d) and set(v['Вхождение XCAF'] for v in rows)==set(d),'0265 occurrence CSV names mismatch')
 elif sid in ('0266','0267','0268'):
  a,d,geo=check.check_model(step);sp,cc,oc=(folder/n for n in ('specification.pdf','specification.csv','occurrences.csv'))
  if sid=='0267':gs=check.views(a,d);e=check.check_pdf(pdf,a,d,geo,gs)
  else:e=check.check_pdf(pdf,a,d,geo)
  spec=check.check_spec(sp,cc,oc) if sid=='0266' else check.check_spec(sp,cc,oc,geo)
 else:raise ValueError('missing recovered dispatch '+sid)
 # One exact fresh replay independent of stored report, including each
 # linked specification and both CSVs for every assembly in this wave.
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'candidate.pdf';drawing.render(step,x);need(sha(x)==sha(pdf),'exact recovered PDF replay differs')
  if linked:
   for n,fn in (('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)):
    x=Path(td)/n;fn(x);need(sha(x)==linked[n],'exact linked replay differs '+n)
 # Independent common selected form1 graph gate from corrected218. Explicit
 # assembly full designation authority; no graph26 on Form2.
 from pdf_form1_aux_gate import review
 full=r.get('drawing_designation',r['designation']);need(full in (r['designation'],r['designation']+' СБ',r['designation']+'СБ'),'full designation authority ambiguous')
 aux=review(pdf,full,required=True,field26_width_mode='paper_06' if sid in ('0249','0253') else 'digital')
 need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','required graph19–26 not proven')
 # Geometry reports should be serializable witness dictionaries, not raw
 # OCCT objects. Preserve actual measurements and avoid blindly relabeling
 # old negative suite.
 evidence={'geometry':geo,'pdf':e,'auxiliary_gate':aux,'exact_pdf_replay':True,'historical_recovered_negative_count':neg,'historical_negative_report_sha256':sha(folder/'report.json'),'manufacturing_release_allowed':False}
 if linked:evidence['specification']=spec;evidence['linked_sha256']=linked;evidence['exact_linked_replay']=True
 return {'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'recovered_educational_actual_cad_pdf_and_linked_replay','shape_signature':profile+'_fixed_nominal_'+r['revision'],'evidence':evidence,'manufacturing_release_allowed':False,'prebind_verified_linked_assets_not_registry_accepted':prebind}
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('profile',choices=PROFILES);cli.add_argument('step',type=Path);cli.add_argument('pdf',type=Path);cli.add_argument('passport',type=Path);cli.add_argument('--prebind-0265',action='store_true');a=cli.parse_args()
 print(json.dumps(body(Path(__file__).resolve().parents[1],a.profile,a.step,a.pdf,a.passport,prebind=a.prebind_0265),ensure_ascii=False,allow_nan=False))
