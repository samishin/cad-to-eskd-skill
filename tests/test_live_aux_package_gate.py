"""No arbitrary auxiliary-proof file passes a generated current package, even rehashed."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[1];CLI=R/'scripts/spurv.py'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args,code=0):
 c=subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True,timeout=240);assert c.returncode==code,(args,c.returncode,c.stdout,c.stderr);return json.loads(c.stdout)
with tempfile.TemporaryDirectory() as td:
 p=Path(td);cases=[]
 for profile in ('flange','bent_section'):
  base=p/profile;run('demo','--profile',profile,'--out',base);assert run('verify',base)['status']=='hashes_match';cases.append({'profile':profile,'positive':'exact current package'})
  for mutation in ('missing-rehashed','false-proof-rehashed','unbound-proof-rehashed'):
   bad=p/(profile+'-'+mutation);shutil.copytree(base,bad);receipt=bad/'package.json';r=json.loads(receipt.read_text());proof=bad/'form1-aux-review.json'
   if mutation=='missing-rehashed':proof.unlink();r['files_sha256'].pop(proof.name)
   else:
    d=json.loads(proof.read_text());d['field26']={'status':'BOGUS'} if mutation=='false-proof-rehashed' else {};proof.write_text(json.dumps(d,ensure_ascii=False));r['files_sha256'][proof.name]=h(proof)
   receipt.write_text(json.dumps(r,ensure_ascii=False));out=run('verify',bad,code=2);assert out['manufacturing_release_allowed'] is False;cases.append({'profile':profile,'negative':mutation,'reason':out['reason']})
 print(json.dumps({'positive':2,'negative':6,'cases':cases,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
