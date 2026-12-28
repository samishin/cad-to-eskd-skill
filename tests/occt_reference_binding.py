"""Rebind hash metadata and corrupt underlying PDF / requirements, must still fail closed."""
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
import fitz
root=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as td:
    b=Path(td);(b/'scripts').mkdir();shutil.copyfile(root/'scripts/occt_reference_pair.py',b/'scripts/occt_reference_pair.py')
    f=b/'examples/hlr-0061';f.parent.mkdir();shutil.copytree(root/'examples/hlr-0061',f,ignore=shutil.ignore_patterns('__pycache__'))
    step=f/'SPURV-0061.step';pdf=f/'SPURV-0061.pdf';pas=f/'corpus-passport.json';req=f/'requirements.json'
    def run(*paths):
        return subprocess.run([sys.executable,str(b/'scripts/occt_reference_pair.py'),'double_keyway_shaft',*map(str,paths)],capture_output=True,text=True,timeout=60)
    p=run(step,pdf,pas);assert p.returncode==0,p.stderr
    # Wrong PDF but no old-hash shortcut: the checker sees actual mutating content.
    tmp=f/'masked.pdf'
    with fitz.open(str(pdf)) as d:
        U=72/25.4
        d[0].draw_rect(fitz.Rect(*[q*U for q in (525,185,550,201)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(tmp))
    tmp.replace(pdf);p=run(step,pdf,pas)
    assert p.returncode!=0 and 'dimension stroke occluded' in p.stderr,p.stderr
    shutil.copyfile(root/'examples/hlr-0061/SPURV-0061.pdf',pdf)
    r=json.loads(req.read_text());r['keyways'][0]['Ra_floor']=6.3;req.write_text(json.dumps(r))
    bind=json.loads(pas.read_text());bind['profile_requirements_sha256']=sha(req);pas.write_text(json.dumps(bind))
    p=run(step,pdf,pas);assert p.returncode!=0 and 'built-in profile passport has changed' in p.stderr,p.stderr
print('PASS: original accepted; altered PDF and rebound altered passport rejected')
