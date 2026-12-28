"""Actual local Git clones; does not touch the user's GitHub repository."""
import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
src=Path(sys.argv[1]).resolve(); assets=src
manifest=json.loads((src/'examples/gearbox-bundle.json').read_text())
# Parse FILES literal, without executing other code or importing CAD.
import ast
tree=ast.parse((src/'scripts/check_bundle.py').read_text())
assignment=next(a for a in tree.body if isinstance(a,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FILES' for t in a.targets))
paths=ast.literal_eval(assignment.value)
assert set(paths)==set(manifest['sha256']) and len(paths)==34
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE,text=True).strip()
def report(clone):
    checks={p:sha(clone/p)==manifest['sha256'][k] for k,p in paths.items()}
    return [p for p,v in checks.items() if not v]
def verify(clone):
    r=subprocess.run([sys.executable,str(clone/'scripts/check_bundle.py')],capture_output=True,text=True,timeout=120)
    if r.returncode==0:
        data=json.loads(r.stdout);assert data['files_checked']==34 and data['package_integrity']=='pass' and data['production_allowed'] is False
    return {'code':r.returncode,'status':'pass' if r.returncode==0 else 'rejected','detail':r.stderr.strip()[:500] if r.returncode else ''}
with tempfile.TemporaryDirectory(prefix='spurv-eol-') as td:
    root=Path(td);repo=root/'source';repo.mkdir()
    for path in list(paths.values())+['examples/gearbox-bundle.json']:
        target=repo/path;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src/path,target)
    shutil.copytree(src/'scripts',repo/'scripts',ignore=shutil.ignore_patterns('__pycache__'))
    assert report(repo)==[]
    git(repo,'init','--initial-branch=main');git(repo,'config','core.autocrlf','false');git(repo,'config','user.name','Local regression fixture');git(repo,'config','user.email','fixture@example.invalid')
    git(repo,'add','.');git(repo,'commit','-m','Fixture: exact original bytes')
    before=git(repo,'rev-parse','HEAD')
    rows=[]
    def clone_case(label,rev,autocrlf):
        dest=root/label
        subprocess.run(['git','clone','-q','-c','core.autocrlf='+autocrlf,'--no-local',str(repo),str(dest)],check=True)
        git(dest,'checkout','--detach',rev)
        mismatches=report(dest)
        rows.append({'test':label,'core_autocrlf':autocrlf,'mismatch_count':len(mismatches),'mismatches':mismatches,'check_bundle':verify(dest)})
    clone_case('unprotected-false',before,'false')
    clone_case('unprotected-true',before,'true')
    shutil.copyfile(assets/'.gitattributes',repo/'.gitattributes')
    git(repo,'add','.gitattributes');git(repo,'commit','-m','Protect fixture bytes only')
    after=git(repo,'rev-parse','HEAD')
    diff=git(repo,'diff','--name-only',before,after)
    assert diff=='.gitattributes'
    for p in paths.values():assert git(repo,'rev-parse',before+':'+p)==git(repo,'rev-parse',after+':'+p)
    clone_case('protected-false',after,'false')
    clone_case('protected-true',after,'true')
    for row in rows:
        expect=row['test']=='unprotected-true'
        assert (row['mismatch_count']>0)==expect,(row,expect)
        assert (row['check_bundle']['code']!=0)==expect,(row,expect)
    result={'git_version':git(repo,'--version'),'tests':rows,'fixture_objects_unchanged':34,'commit_changed_only':diff,'windows_tested':False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
