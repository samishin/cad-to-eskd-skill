from pathlib import Path
import ast,sys,json,fitz,hashlib
R=Path.cwd()/'recovery/preview33-final358-work';C=R.parent/'preview33-final358-control'
sys.path.insert(0,str(R/'scripts'));from shared_spec_form2 import check_form2
import release_status as rs
s=rs.registry_snapshot(R,R/'examples/corpus-v1.json');o=rs.read(R/'verification/spec-form2-current.json')
for q in o['sheets']:
 des=q['document_designation'];src=q.get('name_authority');raw=s['details'][q['id']]['profile_requirements']
 if src and '.py::' in src:
  f,var=src.split('::');t=ast.parse((R/f).read_text());name=next(ast.literal_eval(n.value)for n in t.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id==var for v in n.targets))
 elif src and '.json::' in src:
  f,var=src.split('::');p=rs.read(R/f)[var];a=[p] if var=='subassembly'else list(p.values());name=next(v['name']for v in a if v['designation']==des)
 elif src:name=rs.read(R/src)['name']
 else:name=raw['name']
 p=R/q['spec_path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==q['spec_sha256']
 with fitz.open(p)as d:
  assert len(d)==1
  ev=check_form2(d[0],des,name if q['id'] in ('СПУРВ.0027','СПУРВ.0037') else name+' Спецификация')
 assert ev==q['evidence'],(q['id'],des)
o['scope']='fresh exact physical Form2 selected title block on all 53 linked separate specification PDFs, source-bound designation/name; not full ordinary specification blank or manufacturing release'
(C/'spec-current.json').write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n');print('53 exact')
