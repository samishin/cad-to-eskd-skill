"""Sequential isolated old profile build, exact replay and negative tests."""
import json,sys,subprocess,tempfile,os,shutil,hashlib
from pathlib import Path
ROOT=Path(__file__).parent.resolve()
sys.path.insert(0,str(ROOT/'scripts'))
LIB='/usr/lib/freecad-python3/lib'
BASE=ROOT.parents[1]/'recovery/preview24-exact'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for id,folder,module,stepfile in [('0052','opposite-cones','opposite_cones','original.step'),('0053','opposed-blind-bores','opposed_bores','holder.step')]:
    p=ROOT/'examples'/folder;old=BASE/'examples'/folder;step=p/stepfile;reqp=p/'requirements.json';pdf=p/'drawing.pdf'
    assert sha(step)==sha(old/stepfile) and sha(reqp)==sha(old/'requirements.json')
    req=json.loads(reqp.read_text())
    cmd=['/usr/bin/python3',str(ROOT/'scripts'/f'{module}_geometry.py'),str(step),str(reqp),'--freecad-lib',LIB]
    g=json.loads(subprocess.check_output(cmd,text=True))
    m=__import__(module+'_sheet')
    m.draw(pdf,g,req)
    evidence=m.audit(pdf,g,req)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);fresh=tmp/'repeat.pdf';m.draw(fresh,g,req);assert sha(fresh)==sha(pdf)
        if id=='0052':
            subprocess.run(['/usr/bin/python3',str(p/'build.py'),td],check=True,capture_output=True,env={**os.environ,'PYTHONPATH':LIB})
            for f in (stepfile,'requirements.json','drawing.pdf'):shutil.copy2(p/f,tmp/f)
            logs=subprocess.check_output([sys.executable,str(ROOT/'tests/opposite_cones.py'),LIB,td],text=True)
        else:
            logs=subprocess.check_output([sys.executable,str(ROOT/'tests/opposed_bores.py'),LIB],text=True)
    (ROOT/f'{id}-profile-report.json').write_text(json.dumps({'id':id,'source_step_sha256':sha(step),'source_requirements_sha256':sha(reqp),'new_pdf_sha256':sha(pdf),'old_pdf_sha256':sha(old/'drawing.pdf'),'geometry':g,'profile_evidence':evidence,'negative_suite':logs.strip(),'byte_exact_pdf_replay':True,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2)+'\n')
    print(id,sha(pdf),logs.strip(),flush=True)
