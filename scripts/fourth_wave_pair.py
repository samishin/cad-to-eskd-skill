"""Fixed educational actual pair replay for 0309–0328. Not a generic generator."""
from pathlib import Path
import hashlib,json,sys,tempfile,argparse,re
sys.dont_write_bytecode=True
from fourth_wave_routes import PROFILES,SHARED_HELPERS
from fourth_wave_inventory_guard import validate_leaf,validate_shared
R=Path(__file__).resolve().parents[1];sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(n,msg):
 if not n:raise ValueError(msg)
parser=argparse.ArgumentParser();parser.add_argument('profile',choices=PROFILES);parser.add_argument('step',type=Path);parser.add_argument('pdf',type=Path);parser.add_argument('passport',type=Path);args=parser.parse_args()
meta=PROFILES[args.profile];sid=meta['sid'];leaf=R/'examples'/('hlr-'+sid)
step=leaf/f'SPURV-{sid}.step';pdf=leaf/f'SPURV-{sid}.pdf';req=leaf/'requirements.json';passport=leaf/'corpus-passport.json'
need([x.resolve() for x in (args.step,args.pdf,args.passport)]==[step,pdf,passport],'exact fixed profile received another set')
for rel,h in meta['files'].items():need(sha(R/rel)==h,'source file changed: '+rel)
p=json.load(open(passport));r=json.load(open(req));report=json.load(open(leaf/'report.json'))
need(p==meta['passport'] and p['manufacturing_release_allowed'] is False and report['manufacturing_release_allowed'] is False and r['manufacturing_release_allowed'] is False,'source/authority mismatch')
need(r['designation']==p['designation'] and r['revision']==p['revision'],'structured raw authority mismatch')
need(sha(leaf/'report.json')==meta['report_sha256'] and sha(req)==meta['raw_requirements_sha256'] and sha(step)==p['step_sha256'] and sha(pdf)==p['pdf_sha256'],'source hash mismatch')
leaf_guard=validate_leaf(R,leaf,meta);validate_shared(R,leaf,meta,SHARED_HELPERS)
sys.path[:0]=[str(leaf),str(R/'scripts')];import check,drawing
need(Path(check.__file__).resolve()==leaf/'check.py' and Path(drawing.__file__).resolve()==leaf/'drawing.py','wrong leaf')
extra={};linked=meta['linked_sha256'];need(linked==p.get('linked_sha256',{}),'linked authority')
if sid in ('0309','0312','0314','0317','0327'):
 s,geo=check.check_model(step);e=check.check_pdf(pdf,s,geo)
 import physical_audit
 extra['physical']=physical_audit.inspect(pdf)
elif sid in ('0310','0313','0318'):
 s,geo=check.check_model(step);gs=check.views(s);e=check.check_pdf(pdf,s,gs)
elif sid in ('0311','0315','0326'):
 s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs)
elif sid in ('0316','0319'):
 s,geo=check.check_model(step);gs=drawing.actual(str(step.resolve()),sha(step));e=check.verify_pdf(pdf,gs,heavy=True)
 if sid=='0316':
  import address_audit,halfspace_audit,section_letter_audit
  extra['address']=address_audit.audit(step);extra['halfspace']=halfspace_audit.audit(step);extra['section_letter']=section_letter_audit.audit()
 else:
  import section_address_audit
  extra['section_address']=section_address_audit.audit(step)
elif sid in ('0320','0325'):
 s,gs,geo=check.check_model(step);e=check.check_pdf(pdf,s,gs,True)
elif sid=='0321':
 check.validate_authority();a,d,gs,geo=check.check_model(step);e=check.check_pdf(pdf,d,gs);extra['specifications']={}
 for w,suff in [('root',''),('A','-A')]:extra['specifications'][w]=check.check_spec(leaf/f'specification{suff}.pdf',leaf/f'specification{suff}.csv',w)
 extra['occurrences']=check.check_occ(leaf/'occurrences.csv');extra['expanded']=check.check_expanded(leaf/'expanded.csv',geo['native_inventory'])
elif sid=='0322':
 a,d,geo=check.check_model(step);gs=check.views(a,d);e=check.check_pdf(pdf,a,d,geo,gs)
 extra['specification']=check.check_spec(leaf/'specification.pdf',leaf/'specification.csv',leaf/'occurrences.csv',geo)
elif sid=='0323':
 a,d,geo=check.check_model(step);e=check.check_pdf(pdf,a,d,geo)
 extra['specification']=check.check_spec(leaf/'specification.pdf');check.check_csv(leaf/'specification.csv');check.check_csv(leaf/'occurrences.csv',True)
 import physical_audit
 extra['physical']=physical_audit.inspect(pdf)
elif sid=='0324':
 a,d,geo=check.check_model(step);e=check.verify_pdf(pdf,a,d,geo,heavy=True);extra['specification']=check.check_spec(leaf/'specification.pdf',leaf/'specification.csv',leaf/'occurrences.csv',geo)
 import section_contact_audit,physical_ink_audit
 extra['section_contact']=section_contact_audit.audit(step);extra['physical_ink']=physical_ink_audit.audit()
elif sid=='0328':
 s,geo=check.audit(step);gs=check.views(s);e=check.check_pdf(pdf,s,gs)
else:raise ValueError('missing dispatch '+sid)
# Some geometry checkers retain transient OCP objects; only actual quantitative report fields exported.
geo.pop('actual_views',None)
# Standalone selected physical glyph witness for each PDF, using exact local checker when appropriate.
extra['glyph']={}
pdfs=[pdf]+[leaf/n for n in linked if n.endswith('.pdf')]
for q in pdfs:
 if sid in ('0309','0311','0312','0314','0315','0316','0319','0321','0324','0326'):
  from glyph_audit import review_layer_pair
  v=review_layer_pair(q,q);need(not v['overlap_cases'],'fresh glyph overlap '+q.name)
 elif sid in ('0317','0323','0327'):
  # Use the exact author module's imported source-separated review, not a substitute.
  from glyph_audit import review
  v=review(q);need(not v['findings'],'fresh local glyph overlap '+q.name)
 elif sid in ('0310','0313','0318'):
  v=check.screen(q);need(v['state']=='NO_SELECTED_INK_OVERLAP' and not v['findings'],'fresh author glyph overlap '+q.name)
 else:
  from pdf_glyph_collision_screen import screen
  v=screen(q,600);need(v['state']=='NO_SELECTED_INK_OVERLAP' and not v['findings'],'fresh glyph overlap/unknown '+q.name)
 extra['glyph'][q.name]=v
# Preserve the author width screen, including its per-page failure condition.
if sid in ('0310','0313','0318'):
 width=check.width_screen(pdf);need(all(x['candidate_paths_below']==0 for x in width['pages']),'author line width screen');extra['paper_line_width_screen']=width
elif sid in ('0322','0328'):
 from pdf_paper_line_width_screen import screen as width_screen
 extra['paper_line_width_screen']={}
 for q in pdfs:
  width=width_screen(q);need(all(x['candidate_paths_below']==0 for x in width['pages']),'physical line width screen '+q.name);extra['paper_line_width_screen'][q.name]=width
# Independent shared Form2 gate, never infer child document identity from suffix.
if linked:
 from shared_spec_form2 import check_form2
 import fitz
 extra['form2_shared']={}
 for n in linked:
  if not n.endswith('.pdf'):continue
  if sid=='0321' and n=='specification-A.pdf':ident=r['subassembly']
  else:
   need(n=='specification.pdf','unrecognized specification name');ident=r
  with fitz.open(leaf/n) as doc:extra['form2_shared'][n]={'document_designation':ident['designation'],'evidence':check_form2(doc[0],ident['designation'],ident['name']+' Спецификация')}
with tempfile.TemporaryDirectory() as td:
 q=Path(td)/'repeat.pdf';drawing.render(step,q);need(sha(q)==sha(pdf),'PDF exact replay failed')
 # Exact independently regenerated CAD and printed replay, matching author-specific checks.
 if sid in ('0317','0327'):
  from geometry import model
  from glyph_audit import review
  rs=Path(td)/'fresh.step';rf=Path(td)/'fresh.pdf';model(rs);drawing.render(rs,rf)
  norm=lambda p:re.sub(rb"(?<=FILE_NAME\('Open CASCADE Shape Model',)'[^']+'",b"'TIMESTAMP'",p.read_bytes(),count=1)
  need(norm(step)==norm(rs) and sha(rf)==sha(pdf),'fresh independent normalized STEP/PDF replay')
  extra['fresh_independent_step_pdf_exact']=True
  if sid=='0317':
   bad=Path(td)/'old-caption.pdf';drawing.render(step,bad,'old_caption_overlap');v=review(bad);need(any(q['text']=='В–В' for q in v['findings']),'old caption collision not detected')
   extra['old_caption_overlap_rejected']=True
 if sid=='0323':
  from geometry import make_model
  from assembly_intake import read_inventory
  rs=Path(td)/'fresh.step';rf=Path(td)/'fresh.pdf';make_model(rs);drawing.render(rs,rf)
  def contract(r):return [(x['occurrence_name_observed'],x['address_xcaf'],x['definition_label'],x['world_matrix_mm']) for x in r['occurrences'] if x['kind']=='leaf']
  need(contract(read_inventory(step))==contract(read_inventory(rs)) and sha(rf)==sha(pdf),'fresh independent XCAF and PDF replay')
  extra['fresh_independent_step_pdf_exact']=True;extra['exact_actual_XCAF_contract']=True
 if sid=='0321':
  for w,suff in [('root',''),('A','-A')]:
   for n,fun in [(f'specification{suff}.pdf',drawing.specification),(f'specification{suff}.csv',drawing.spec_csv)]:
    q=Path(td)/n;fun(q,w);need(sha(q)==linked[n],'exact linked replay '+n)
  for n,fun in [('occurrences.csv',drawing.occurrences_csv),('expanded.csv',drawing.expanded_csv)]:
   q=Path(td)/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
 elif linked:
  for n,fun in [('specification.pdf',drawing.specification),('specification.csv',drawing.spec_csv),('occurrences.csv',drawing.occurrences_csv)]:
   q=Path(td)/n;fun(q);need(sha(q)==linked[n],'exact linked replay '+n)
from pdf_form1_aux_gate import review
full=r.get('drawing_designation',p.get('drawing_designation',p['designation']));need(full in (p['designation'],p['designation']+' СБ'),'full designation authority')
aux=review(pdf,full,required=True,field26_width_mode=meta['field26_width_mode']);need(aux['status']=='CHECKED_SELECTED_GRAPH19_26','shared aux gate failed')
extra['source_inventory_guard']=leaf_guard;extra['shared_helper_guard']=validate_shared(R,leaf,meta,SHARED_HELPERS,sys.modules)
print(json.dumps({'pdf_sha256':sha(pdf),'step_sha256':sha(step),'requirements_sha256':sha(passport),'audit':'fourth_wave_actual_cad_pdf_and_linked_replay','shape_signature':p['profile']+'_fixed_nominal_'+r['revision'],'evidence':{'geometry':geo,'pdf':e,'extra':extra,'auxiliary_gate':aux,'exact_pdf_replay':True,'exact_linked_replay':bool(linked),'linked_sha256':linked,'historical_report_sha256':sha(leaf/'report.json'),'historical_report_negative_count':meta['negative_count_observed'],'additional_physical_negative_counts':meta['additional_physical_negative_counts'],'manufacturing_release_allowed':False},'manufacturing_release_allowed':False},ensure_ascii=False,allow_nan=False))
