"""Exact fixed-leaf inventory and source-only import loader. No unknown executable/cache shadowing."""
from pathlib import Path
import hashlib,os,sys,importlib.abc,importlib.util
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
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
   q=p/n;rel=q.relative_to(leaf).as_posix();need(not q.is_symlink(),'symlink directory '+rel)
   if n=='__pycache__':
    need(not any(q.iterdir()),'unexpected bytecode/source cache '+rel);dirs.remove(n)
   else:need(any(k.startswith(rel+'/') for k in expected),'unexpected directory '+rel)
  for n in files:
   q=p/n;rel=q.relative_to(leaf).as_posix();need(q.is_file() and not q.is_symlink() and rel in expected,'unexpected member '+rel)
   need(sha(q)==expected[rel],'changed fixed leaf member '+rel);seen.add(rel)
 need(seen==set(expected),'missing fixed leaf members '+str(sorted(set(expected)-seen)))
 return {'exact_regular_leaf_members':len(seen),'unexpected_module_policy':'fail_closed','bytecode_cache_policy':'empty cache only; exact bound loader compiles checked source, never loads pyc'}
def source_map(root,leaf,meta,shared):
 root=Path(root).resolve();leaf=Path(leaf).resolve();prefix=leaf.relative_to(root).as_posix()+'/'
 need(meta['shared_resolution']=='exact_author_leaf_first_with_bound_import_finder' and not meta.get('shared_root_overrides'),'unsupported import order')
 mapping={}
 for name,h in shared.items():
  q=root/'scripts'/(name+'.py');need(q.is_file() and not q.is_symlink() and sha(q)==h,'shared root helper changed '+name)
  mapping[name]=(q,h)
 for name,h in meta['files'].items():
  if not name.startswith(prefix):continue
  rel=name[len(prefix):]
  if not rel.endswith('.py') or '/' in rel or not Path(rel).stem.isidentifier():continue
  q=leaf/rel;need(q.is_file() and not q.is_symlink() and sha(q)==h,'local helper changed '+rel)
  mapping[Path(rel).stem]=(q,h)
 return mapping
class BoundLoader(importlib.abc.Loader):
 def __init__(self,path,digest):self.path=Path(path);self.digest=digest
 def create_module(self,spec):return None
 def exec_module(self,module):
  need(not self.path.is_symlink(),'symlink source import')
  raw=self.path.read_bytes();need(hashlib.sha256(raw).hexdigest()==self.digest,'source changed before execution '+str(self.path.name))
  exec(compile(raw,str(self.path),'exec'),module.__dict__)
class BoundFinder(importlib.abc.MetaPathFinder):
 def __init__(self,mapping):self.mapping=mapping
 def find_spec(self,fullname,path=None,target=None):
  if fullname in self.mapping:
   p,h=self.mapping[fullname];return importlib.util.spec_from_file_location(fullname,p,loader=BoundLoader(p,h))
  return None
def install_bound_imports(mapping):
 need(not (set(mapping)&set(sys.modules)),'preloaded fixed modules '+str(sorted(set(mapping)&set(sys.modules))))
 f=BoundFinder(mapping);sys.meta_path.insert(0,f);return f
def verify_imports(root,leaf,mapping,modules):
 root=Path(root).resolve();leaf=Path(leaf).resolve();seen={}
 for name,module in modules.items():
  q=getattr(module,'__file__',None)
  if not q:continue
  path=Path(q).resolve()
  if name in mapping:
   expected,digest=mapping[name];need(path==expected.resolve() and sha(path)==digest and isinstance(getattr(module,'__loader__',None),BoundLoader),'wrong exact source import '+name);seen[name]=str(path.relative_to(root))
  elif path.is_relative_to(leaf) or path.is_relative_to(root/'scripts'):
   # Dispatcher itself and its metadata are imported before loader installation.
   need(name in ('__main__','seventh_wave_inventory_guard','seventh_wave_routes','seventh_wave_pair'),'unbound local import '+name)
 return {'exact_bound_imports':seen,'imported_count':len(seen),'no_unbound_local_imports':True}

def validate_external(root,meta):
 root=Path(root).resolve();sid=meta['sid'];prefix='verification/seventh-wave-author-source/'+sid+'/'
 fields=meta.get('external_verification_files',{})
 for n,h in fields.items():
  q=root/n
  need(n.startswith(prefix) and '..' not in Path(n).parts and q.is_file() and not q.is_symlink() and q.resolve().is_relative_to((root/prefix).resolve()) and sha(q)==h,'external author proof changed '+n)
  ancestor=q.parent
  while ancestor!=root:
   need(not ancestor.is_symlink(),'external proof path symlink '+n);ancestor=ancestor.parent
 folder=root/prefix
 if folder.exists():
  need(not folder.is_symlink() and folder.is_dir(),'external proof namespace invalid')
  actual=set()
  for q in folder.rglob('*'):
   need(not q.is_symlink(),'external proof namespace symlink')
   if q.is_file():actual.add(q.relative_to(root).as_posix())
  need(actual==set(fields),'extra/missing external proof files')
 else:need(not fields,'external proof namespace missing')
 return {'exact_external_proof_files':len(fields),'storage':'per-author isolated evidence namespace; no shared overwrite'}
