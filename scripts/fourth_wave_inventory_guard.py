"""Exact fixed-leaf import guard. No unknown executable/module shadowing."""
from pathlib import Path
import hashlib,os
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(b,msg):
 if not b:raise ValueError(msg)
def validate_leaf(root,leaf,meta):
 root=Path(root).resolve();leaf=Path(leaf)
 need(leaf.parent.resolve()==(root/'examples').resolve() and not leaf.is_symlink() and leaf.is_dir(),'fixed leaf folder')
 prefix=leaf.relative_to(root).as_posix()+'/'
 expected={n[len(prefix):]:h for n,h in meta['files'].items() if n.startswith(prefix)}
 need(expected and 'check.py' in expected and 'drawing.py' in expected,'missing expected source inventory')
 seen=set()
 for dirpath,dirs,files in os.walk(leaf,followlinks=False):
  p=Path(dirpath)
  for n in dirs[:]:
   q=p/n;rel=q.relative_to(leaf).as_posix()
   need(not q.is_symlink(),'symlink directory in fixed leaf '+rel)
   if n=='__pycache__':
    need(not any(q.iterdir()),'unexpected bytecode/source cache '+rel)
    dirs.remove(n)
   else:need(any(k.startswith(rel+'/') for k in expected),'unexpected package/directory '+rel)
  for n in files:
   q=p/n;rel=q.relative_to(leaf).as_posix()
   need(q.is_file() and not q.is_symlink() and rel in expected,'unexpected or nonregular fixed leaf member '+rel)
   need(sha(q)==expected[rel],'changed fixed leaf member '+rel);seen.add(rel)
 need(seen==set(expected),'missing fixed leaf members '+str(sorted(set(expected)-seen)))
 return {'exact_regular_leaf_members':len(seen),'unexpected_module_policy':'fail_closed','bytecode_cache_policy':'empty cache only; no untrusted precompiled modules'}
def validate_shared(root,leaf,meta,shared,modules=None):
 root=Path(root);leaf=Path(leaf);prefix=leaf.relative_to(root).as_posix()+'/'
 mode=meta.get('shared_resolution')
 need(mode in ('author_root_first','author_leaf_first'),'missing explicit author import order')
 for name,h in shared.items():
  local=leaf/(name+'.py');common=root/'scripts'/(name+'.py');rel=prefix+name+'.py'
  need(common.is_file() and not common.is_symlink() and sha(common)==h,'shared root helper source changed '+name)
  if rel in meta['files']:
   need(local.is_file() and not local.is_symlink() and sha(local)==meta['files'][rel],'shared leaf helper source changed '+name)
  override=meta.get('shared_root_overrides',[])
  need(set(override)<=set(shared),'unknown shared import override')
  p=local if mode=='author_leaf_first' and name not in override and rel in meta['files'] else common
  if modules is not None and name in modules:
   q=getattr(modules[name],'__file__',None)
   need(q is not None and Path(q).resolve()==p.resolve(),'shared helper imported from unexpected location '+name)
 return {'shared_helpers_bound':len(shared),'imported_helper_paths_bound':modules is not None,'author_import_order':mode}
