"""Fresh originally stored selected leaf glyph/paper evidence (historic diffs untouched)."""
import json,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;sid=sys.argv[1]
assert sid in ('0235','0239','0240','0242','0244','0246','0247')
root=H/'staging218';f=root/'examples'/('hlr-'+sid);ev=root/'verification'/'aux-migration'/sid
pdf=f/('SPURV-'+sid+'.pdf')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((ev/'current-profile-acceptance.json').read_text())['pdf_sha256']==sha(pdf)
sys.path[:0]=[str(f),str(root/'scripts')]
result={}
for p in sorted(f.glob('*audit.json')):
 if p.name not in ('glyph-audit.json','paper-audit.json','assembly-paper-audit.json','specification-paper-audit.json','assembly-glyph-audit.json','specification-glyph-audit.json'):continue
 old=json.loads(p.read_text());src=f/'specification.pdf' if p.name.startswith('specification-') else pdf
 if 'glyph-audit' in p.name:
  if isinstance(old,dict) and 'state' in old:
   from pdf_glyph_collision_screen import screen
   new=screen(src,600);assert new['state']=='NO_SELECTED_INK_OVERLAP' and not new['findings'],new
  else:
   from glyph_audit import review_layer_pair
   if sid=='0247':new={q.name:review_layer_pair(q,q) for q in (pdf,f/'specification.pdf')};assert all(not x['overlap_cases'] for x in new.values()),new
   else:new=review_layer_pair(src,src);assert not new['overlap_cases'],new
 else:
  from pdf_paper_line_width_screen import screen
  new=screen(src);assert all(x['candidate_paths_below']==0 for x in new['pages']),new
 result[p.name]=new
summ={}
for n,new in result.items():
 p=f/n;prior=ev/('prior-'+n);assert not prior.exists();prior.write_bytes(p.read_bytes());p.write_text(json.dumps(new,ensure_ascii=False,indent=2)+'\n')
 summ[n]={'old_sha256':sha(prior),'new_sha256':sha(p),'current_pdf_sha256':sha(f/'specification.pdf' if n.startswith('specification-') else pdf)}
(ev/'stored-screens-transition.json').write_text(json.dumps(summ,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'id':sid,'screens':summ},ensure_ascii=False))
