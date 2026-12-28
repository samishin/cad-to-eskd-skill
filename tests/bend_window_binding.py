"""Mutation of linked DXF even with new manifest hash must not pass full pair audit."""
from pathlib import Path
import tempfile,hashlib,shutil,subprocess,sys,json
import ezdxf
root=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as work:
    b=Path(work);(b/'scripts').mkdir();shutil.copyfile(root/'scripts/occt_reference_pair.py',b/'scripts/occt_reference_pair.py')
    f=b/'examples/hlr-0062';f.parent.mkdir();shutil.copytree(root/'examples/hlr-0062',f,ignore=shutil.ignore_patterns('__pycache__'))
    args=[sys.executable,str(b/'scripts/occt_reference_pair.py'),'bend_window',str(f/'SPURV-0062.step'),str(f/'SPURV-0062.pdf'),str(f/'corpus-passport.json')]
    a=subprocess.run(args,capture_output=True,text=True,timeout=60);assert a.returncode==0,a.stderr
    # Extend the upper BEND line by 0.4 mm into the physical cut edge; preserve number of entities.
    path=f/'layout-diagnostic.dxf';d=ezdxf.readfile(path);line=next(e for e in d.modelspace() if e.dxf.layer=='BEND')
    p=line.dxf.end;line.dxf.end=(p.x,p.y+.4,0);d.saveas(path)
    a=subprocess.run(args,capture_output=True,text=True,timeout=60);assert a.returncode!=0 and 'Не совпала привязка' in a.stderr,a.stderr
    pas=f/'corpus-passport.json';j=json.loads(pas.read_text());j['linked_sha256']['layout-diagnostic.dxf']=sha(path);pas.write_text(json.dumps(j))
    a=subprocess.run(args,capture_output=True,text=True,timeout=60)
    assert a.returncode!=0 and 'CUT/BEND segment overlap' in a.stderr,a.stderr
print('PASS: actual linked DXF, changed hash and rebound partial CUT/BEND overlap rejected')
