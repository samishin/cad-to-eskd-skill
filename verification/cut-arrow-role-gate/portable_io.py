"""Read-only package intake and explicit non-source output paths."""
import argparse,hashlib,json,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
MAN=H/'SOURCE-MANIFEST.sha256'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def intake():
 if not __debug__:raise RuntimeError('Assertions must not be disabled: omit -O/PYTHONOPTIMIZE')
 expected={}
 for row in MAN.read_text().splitlines():
  digest,rel=row.split('  ',1);p=H/rel
  if Path(rel).is_absolute() or '..' in Path(rel).parts or rel in expected or p.is_symlink() or not p.is_file():raise ValueError('Unsafe source inventory: '+rel)
  if len(digest)!=64 or sha(p)!=digest:raise ValueError('Source inventory hash mismatch: '+rel)
  expected[rel]=digest
 inv={str(p.relative_to(H)) for p in H.rglob('*') if p.is_file() and p!=MAN}
 if inv!=set(expected):raise ValueError('Unexpected/missing source inventory: '+str(sorted(inv^set(expected))))
 if sha(H/'cut_arrow_gate.py')!='b2fa743cfe336d98cf3ad821eab0949016ea6c65db72cd9732995c22d0b61298':raise ValueError('Unaudited V7 checker')
 return sha(MAN)
def cli(description,default_name):
 p=argparse.ArgumentParser(description=description);p.add_argument('--repo-root',type=Path,default=H.parent.parent,help='repository with the pinned current examples');p.add_argument('--output',type=Path,help='new report outside repository; defaults to a dedicated temporary directory')
 a=p.parse_args();root=a.repo_root.resolve();root.is_dir() or p.error('repo root not found')
 out=a.output.expanduser().resolve() if a.output else Path(tempfile.mkdtemp(prefix='spurv-cut-arrow-'))/default_name
 if out.is_relative_to(root) or out.is_relative_to(H):p.error('output must be outside source/repository')
 if out.exists():p.error('report output already exists; choose a fresh path')
 if not out.parent.is_dir():p.error('report output parent not found')
 return root,out

def report(out,result):
 with out.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
 print('REPORT',out,file=sys.stderr)
