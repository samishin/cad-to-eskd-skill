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

fs=read(out/'font-label-current.json')['sheets'];fc=read(out/'font-label-current.json')['counts'];ts=read(out/'text-normcheck-current.json')['sheets'];tc=read(out/'text-normcheck-current.json')['counts'];ws=read(out/'paper-linewidth-current.json')['sheets'];a=read(out/'form1-auxiliary-diagnostic-current.json');tr=read(out/'table-reference-screen-current.json')['sheets'];assert len(fs)==len(ts)==len(ws)==len(a['sheets'])==378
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
