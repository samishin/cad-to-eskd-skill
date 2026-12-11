"""Проверка фактической выдачи и отказов на границе публикации."""
import errno
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts"/"assembly_sheet.py"
INPUT=ROOT/"examples"/"assembly-output"/"geometry.json"
FILES={"assembly.pdf","specification.pdf","specification.csv","acceptance.json"}

INJECTION=r"""
import errno, os
from pathlib import Path
import sys
import assembly_sheet as app
import assembly_audit
mode=sys.argv.pop(1)
target=Path(sys.argv[-1])
publish=app.publish_directory
report=Path.write_text
audit=assembly_audit.audit
if mode in ('after-drawing','after-specification'):
    name=mode.removeprefix('after-')
    render=getattr(app,name)
    def interrupted(*args,**kwargs):
        render(*args,**kwargs)
        os._exit(79)
    setattr(app,name,interrupted)
if mode=='after-csv':
    def interrupted(*args):
        os._exit(79)
    assembly_audit.audit=interrupted
if mode=='audit-fail':
    assembly_audit.audit=lambda *a: {'verdict':'fail'}
if mode=='after-report':
    def interrupted(path,*args,**kwargs):
        n=report(path,*args,**kwargs)
        if path.name=='acceptance.json':
            os._exit(79)
        return n
    Path.write_text=interrupted
def boundary(src,dst):
    assert not dst.exists()
    assert {p.name for p in src.iterdir()}=={'assembly.pdf','specification.pdf','specification.csv','acceptance.json'}
    if mode=='empty-race':
        dst.mkdir()
    elif mode=='foreign-race':
        dst.mkdir()
        (dst/'keep').write_bytes(b'foreign')
    elif mode=='exdev':
        raise OSError(errno.EXDEV, 'Тест другой ФС')
    if mode in ('empty-race','foreign-race'):
        (dst.parent/'identity').write_text(str(dst.stat().st_ino))
    publish(src,dst)
    if mode=='after-publish':
        os._exit(79)
app.publish_directory=boundary
app.main()
"""


def run(out, mode=None):
    if mode is None:
        cmd=[sys.executable,str(SCRIPT),str(INPUT),str(out)]
    else:
        cmd=[sys.executable,"-c",INJECTION,mode,str(INPUT),str(out)]
    return subprocess.run(cmd,cwd=SCRIPT.parent,capture_output=True,text=True,timeout=30)


def expect(result, code):
    assert result.returncode==code, (result.args,result.returncode,result.stdout,result.stderr)


def payload(out):
    assert {p.name for p in out.iterdir()}==FILES
    evidence=json.loads((out/"acceptance.json").read_text())
    assert evidence["verdict"]=="reference_pass"
    return {f:(out/f).read_bytes() for f in FILES}


with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    plain=root/"complete"
    expect(run(plain),0)
    good=payload(plain)
    expect(run(plain),2)
    assert payload(plain)==good
    for phase in ("after-drawing","after-specification","after-csv","after-report","audit-fail","exdev"):
        out=root/phase
        expect(run(out,phase),3 if phase=="audit-fail" else 4 if phase=="exdev" else 79)
        assert not out.exists() and not out.is_symlink()
        expect(run(out),0)
        assert payload(out)==good
    for case in ("empty-race","foreign-race"):
        out=root/case
        expect(run(out,case),4)
        assert str(out.stat().st_ino)==(root/"identity").read_text()
        assert {p.name for p in out.iterdir()}==({"keep"} if case=="foreign-race" else set())
        if case=="foreign-race":
            assert (out/"keep").read_bytes()==b"foreign"
    out=root/"after-publish"
    expect(run(out,"after-publish"),79)
    assert payload(out)==good

print("PASS: выдача целиком, остановки, повтор, конфликт двух каталогов и отказ без копирования.")
