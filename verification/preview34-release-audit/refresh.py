"""Fresh selected PDF diagnostics and exact linked authority; no CAD or production release."""
from pathlib import Path
import hashlib,json,sys,ast,collections,importlib.util,fitz
C=Path(__file__).resolve().parent;R=C.parent;root=R/'preview34-final378-work';out=C;reg=root/'examples/corpus-v1.json';report=R/'preview34-root-proof/full-corpus-378.json';strict=json.loads(report.read_bytes());rows=json.loads(reg.read_bytes())['sheets'];v=root/'verification'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,r):p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
sys.path.insert(0,str(root/'scripts'));import pdf_form1_normcheck as stamp,pdf_roughness_screen as rough,pdf_paper_line_width_screen as paper,pdf_text_normcheck as text,pdf_label_font_ratio as font,shared_spec_form2 as spec,release_status as rs
from collections import Counter
from corpus_coverage import coverage
assert len(rows)==len(strict['sheets'])==378 and sha(reg)==strict['manifest_sha256']
# Actual fresh screens on every PDF, explicit hash equality.
write(out/'stamp-current.json',stamp.run(root))
write(out/'roughness-screen-current.json',rough.scan_registry(root,reg))
ws=[];fs=[];ts=[]
for i,r in enumerate(rows):
 p=root/r['pdf'];assert sha(p)==r['pdf_sha256'];ws.append({'id':r['id'],**paper.screen(p)});fs.append({'id':r['id'],'pdf_sha256':r['pdf_sha256'],'witnesses':font.audit(p)});ts.append({'id':r['id'],'pdf_sha256':r['pdf_sha256'],'findings':text.inspect(p)})
 if i%50==0:print('actual pdf screens',i,flush=True)
write(out/'paper-linewidth-current.json',{'scope':'paper-width candidates; no universal conformance or actual plotter validation','manufacturing_release_allowed':False,'sheets':ws})
fc=dict(Counter(w['classification'] for q in fs for w in q['witnesses']));tc=dict(Counter(w['code']for q in ts for w in q['findings']));write(out/'font-label-current.json',{'scope':'fresh selected embedded metrics and raster screen on all current exact PDFs; unknown/review are not passes; no complete normative review','sheets':fs,'counts':fc});write(out/'text-normcheck-current.json',{'scope':'fresh selected text screen only; flags need context and geometry review; no manufacturing approval','sheets':ts,'counts':tc})
tr=[dict(q,witnesses=[w for w in q['witnesses']if w['classification']=='confirmed_table_reference_not_image_label'])for q in fs];tr=[q for q in tr if q['witnesses']];write(out/'table-reference-screen-current.json',{'scope':'fresh selected confirmed physical table references from actual font witness classifications only','sheets':tr,'total':sum(len(q['witnesses'])for q in tr),'manufacturing_release_allowed':False})
sp=importlib.util.spec_from_file_location('aux_scan',v/'preview29/screen_form1_auxiliary.py');aux=importlib.util.module_from_spec(sp);sp.loader.exec_module(aux);a=aux.scan(root);rr={q['id']:q for q in strict['sheets']}
def find_receipts(x):
 if isinstance(x,dict):
  if x.get('status')=='CHECKED_SELECTED_GRAPH19_26':yield x
  for v in x.values():yield from find_receipts(v)
 elif isinstance(x,list):
  for v in x:yield from find_receipts(v)
for q in a['sheets']:
 matches=list(find_receipts(rr[q['id']]['evidence']));chosen=[r for r in matches if r.get('full_designation')==q['designation_authority'] and all(k in r for k in ('field26_width_mode','register_cells','register_gap_mm','ink_glyph_witnesses','ink_line_witnesses'))]
 if chosen:
  x=chosen[0];assert all(k in x for k in ('full_designation','field26_width_mode','register_cells','register_gap_mm','ink_glyph_witnesses','ink_line_witnesses'));q['strict_selected_physical_auxiliary']={k:x[k]for k in ('status','full_designation','field26_width_mode','register_cells','register_gap_mm','ink_glyph_witnesses','ink_line_witnesses')};q['strict_selected_physical_auxiliary'].update(pdf_sha256=q['pdf_sha256'],strict_report_sha256=sha(report),scope='selected physical graph19–26 address and visible ink only; not full glyph/manual/normative review')
a['scope']='fresh source-bound preliminary selected auxiliary vector/text recognition; separately retained current exact strict physical receipt where authoritative; not complete normative review';write(out/'form1-auxiliary-diagnostic-current.json',a)
# All 53 linked separate spec documents are unchanged by this wave. Recheck actual grids + source names.
sr=read(v/'spec-form2-current.json');assert len(sr['sheets'])==53
for q in sr['sheets']:
 p=root/q['spec_path'];assert sha(p)==q['spec_sha256'];raw=read(p.parent/'requirements.json');auth=q.get('name_authority','');name=raw.get('name');des=q['document_designation']
 if 'drawing.py::'in auth:
  script,symbol=auth.split('::');tree=ast.parse((root/script).read_bytes());found=[]
  for st in tree.body:
   if isinstance(st,ast.Assign)and any(isinstance(n,ast.Name)and n.id==symbol for n in st.targets):found.append(ast.literal_eval(st.value))
  assert len(found)==1;(name,)=found
 elif auth.endswith('::subassemblies'):name=raw['subassemblies'][p.stem.rsplit('-',1)[1]]['name'];assert des==raw['subassemblies'][p.stem.rsplit('-',1)[1]]['designation']
 elif auth.endswith('::subassembly'):name=raw['subassembly']['name'];assert des==raw['subassembly']['designation']
 # Older exact source layouts print a second title line, explicitly required by local source.
 fl=p.parent/'form2_layout.py'
 if fl.is_file() and "name+' Спецификация'" in fl.read_text():name+=' Спецификация'
 assert isinstance(name,str)and name,(p,auth,raw.keys())
 with fitz.open(p)as d:
  assert len(d)==1;actual=spec.check_form2(d[0],des,name);assert actual==q['evidence'],(p,actual,q['evidence'])
sr['scope']='fresh exact physical Form2 selected title block on all 53 linked separate specification PDFs; actual independent check_form2 and explicit root/child names, not full blank form or BOM normative acceptance';write(out/'spec-form2-current.json',sr)
write(out/'coverage-current.json',coverage(read(reg),strict))
proof={'scope':'fresh diagnostic evidence only; all 378 PDFs current exact; no complete normative review','registry_sha256':sha(reg),'strict_report_sha256':sha(report),'source_snapshot_sha256':strict['source_snapshot_sha256'],'script_sha256':{k:sha(root/k)for k in ('scripts/pdf_label_font_ratio.py','scripts/pdf_text_normcheck.py','scripts/pdf_table_reference_witness.py','verification/preview29/screen_form1_auxiliary.py','scripts/pdf_paper_line_width_screen.py','scripts/pdf_form1_normcheck.py','scripts/pdf_roughness_screen.py','scripts/shared_spec_form2.py')},'outputs_sha256':{k:sha(out/k)for k in ('font-label-current.json','text-normcheck-current.json','table-reference-screen-current.json','form1-auxiliary-diagnostic-current.json','stamp-current.json','roughness-screen-current.json','paper-linewidth-current.json','spec-form2-current.json','coverage-current.json')},'font_counts':fc,'text_counts':tc,'table_reference_count':sum(len(q['witnesses'])for q in tr),'auxiliary_counts':a['auxiliary_counts'],'field26_counts':a['field26_counts'],'field2_counts':a['field2_counts'],'strict_physical_auxiliary_receipts':sum('strict_selected_physical_auxiliary'in q for q in a['sheets']),'paper_candidates_sheets':sum(any(p['candidate_paths_below']for p in q['pages'])for q in ws),'manufacturing_release_allowed':False,'complete_normative_review':False};write(out/'preview34-screen-refresh-proof.json',proof);print(json.dumps(proof,ensure_ascii=False),flush=True)
