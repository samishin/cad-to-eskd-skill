"""Bounded retry protocol: process simulation, real verified archived PDF."""
import json,sys,tempfile,subprocess,unittest.mock as mock
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/"scripts"))
import shaft_export_worker as w
source=base/"examples/demo-pair/shaft"
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td);profile=tmp/"p.json";target=tmp/"out.pdf"
    profile.write_text(json.dumps(json.loads((source/"report.json").read_text())["shaft"],ensure_ascii=False),encoding="utf-8")
    n=source/"drawing.FCStd";valid=source/"drawing.pdf"
    attempts=[]
    def transient(cmd,**kw):
        f=Path(cmd[3]);attempts.append(f)
        assert not f.exists()
        if len(attempts)==1:
            f.write_bytes(b"%PDF- partial")
            raise subprocess.TimeoutExpired(cmd,kw["timeout"],output=b"SPURV_SHAFT_EXPORT")
        f.write_bytes(valid.read_bytes())
        return subprocess.CompletedProcess(cmd,0,"SPURV_SHAFT_PDF_DONE","")
    r=w.export(n,target,profile,Path("/lib"),per_try=1,_run=transient)
    assert [a["status"] for a in r["attempts"]]==["timeout","verified"]
    assert attempts[0]!=attempts[1] and not attempts[0].exists() and not attempts[1].exists()
    assert w.sha(target)==w.sha(valid)
    print("PASS: timed-out incomplete file discarded; second independent valid PDF published")
    target.unlink()
    with mock.patch.object(w,"_test_only",create=True,side_effect=subprocess.TimeoutExpired("q",1)) as m:
        try:w.export(n,target,profile,Path("/lib"),per_try=1,_run=m)
        except RuntimeError as err:assert "ограниченное" in str(err)
        else:raise AssertionError("all timeouts accepted")
        assert m.call_count==3 and not target.exists()
    print("PASS: bounded 3 timeouts; no publish")
    with mock.patch.object(w,"_test_only",create=True,return_value=subprocess.CompletedProcess([],1,"bad dimensions","")) as m:
        try:w.export(n,target,profile,Path("/lib"),per_try=1,_run=m)
        except RuntimeError as err:assert "отклонён" in str(err)
        else:raise AssertionError("exit failure accepted")
        assert m.call_count==1 and not target.exists()
    print("PASS: semantic process error not retried")
    def invalid(cmd,**kw):
        Path(cmd[3]).write_bytes(b"%PDF-invalid")
        return subprocess.CompletedProcess(cmd,0,"SPURV_SHAFT_PDF_DONE","")
    with mock.patch.object(w,"_test_only",create=True,side_effect=invalid) as m:
        try:w.export(n,target,profile,Path("/lib"),per_try=1,_run=m)
        except (RuntimeError,subprocess.CalledProcessError):pass
        else:raise AssertionError("fake successful worker accepted")
        assert m.call_count==1 and not target.exists()
    print("PASS: invalid candidate never published despite success marker")
