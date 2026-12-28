"""Actual public CLI for S01; synthetic photos only, no OCR or manufacturing."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASE=ROOT/'examples/sketch-intake-S01'; CLI=ROOT/'scripts/spurv.py'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='spurv-photo-cli-') as tmp:
    p=Path(tmp); img=CASE/'fixtures/skew.jpg';obs=CASE/'fixtures/skew.json';approval=CASE/'output/skew-approval-test-only.json'; target=p/'candidate.step'; hashes={f:sha(f) for f in (img,obs,approval)}
    def call(code,*args):
        q=subprocess.run([sys.executable,str(CLI),*map(str,args)],cwd=p,capture_output=True,text=True,timeout=60)
        assert q.returncode==code,(q.returncode,q.stderr,q.stdout);return json.loads(q.stdout)
    r=call(3,'sketch-review',img,obs);assert r['status']=='requires_explicit_confirmation' and not target.exists() and len(r['nominals_mm'])==6
    args=['sketch-step',img,obs,'--confirmation',approval,'--step',target]
    r=call(2,*args);assert r['manufacturing_release_allowed'] is False and not target.exists()
    r=call(2,'sketch-step',CASE/'fixtures/flat.jpg',obs,'--confirmation',approval,'--step',target,'--synthetic-fixture');assert r['manufacturing_release_allowed'] is False and not target.exists()
    r=call(0,*args,'--synthetic-fixture');assert r['manufacturing_release_allowed'] is False and target.is_file() and sha(target)==r['step_sha256'];assert r['step_roundtrip']['one_valid_solid'] is True and r['step_roundtrip']['face_count']==7
    h=sha(target);r=call(2,*args,'--synthetic-fixture');assert sha(target)==h and r['manufacturing_release_allowed'] is False
    assert all(sha(f)==h for f,h in hashes.items())
print('PASS: 5 actual CLI cases, review, synthetic gate, wrong-image rejection, geometric STEP, overwrite rejection; input unchanged')
