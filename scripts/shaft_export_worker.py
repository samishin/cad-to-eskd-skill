"""Bounded isolated retries for the headless FreeCAD shaft PDF export.
Never publish an unchecked result; retries only for process timeout.
"""
from pathlib import Path
import tempfile,subprocess,sys,os,shutil,hashlib,time,json

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def export(native,pdf,profile,lib,*,deadline_seconds=80,per_try=23,max_attempts=3,_run=None):
    if _run is None:_run=subprocess.run
    native,pdf,profile,lib=map(Path,(native,pdf,profile,lib))
    expected=sha(native)
    original_profile=sha(profile)
    result=[]
    started=time.monotonic()
    worker=Path(__file__).with_name("shaft_export_once.py")
    # Short ASCII names reduce filename/print-dialog problems in Qt5.
    for attempt in range(1,max_attempts+1):
        left=deadline_seconds-(time.monotonic()-started)
        if left<=2:break
        with tempfile.TemporaryDirectory(prefix="sv-") as directory:
            tmp=Path(directory)
            model=tmp/"s.FCStd";out=tmp/"d.pdf";pr=tmp/"p.json"
            shutil.copyfile(native,model);shutil.copyfile(profile,pr)
            if sha(model)!=expected or sha(pr)!=original_profile:
                raise RuntimeError("Нативный вход экспорта не совпал по SHA-256.")
            env=os.environ.copy()
            for k,folder in (("HOME","h"),("XDG_RUNTIME_DIR","r"),("XDG_CONFIG_HOME","c"),("XDG_DATA_HOME","a"),("XDG_CACHE_HOME","e")):
                d=tmp/folder;d.mkdir(mode=0o700);env[k]=str(d)
            cmd=[sys.executable,str(worker),str(model),str(out),str(pr),str(lib)]
            t=time.monotonic()
            try:
                proc=_run(cmd,cwd=tmp,env=env,capture_output=True,text=True,timeout=min(per_try,left))
            except subprocess.TimeoutExpired as exc:
                log=exc.stdout or ""
                if isinstance(log,bytes):log=log.decode("utf-8","replace")
                result.append({"attempt":attempt,"status":"timeout","seconds":round(time.monotonic()-t,3),"phase_log":log[-700:]})
                # Never recover a candidate left by a killed Qt process.
                continue
            if proc.returncode:
                raise RuntimeError("Нативный экспорт отклонён: "+proc.stdout[-700:]+proc.stderr[-1300:])
            if "SPURV_SHAFT_PDF_DONE" not in proc.stdout or not out.is_file() or sha(model)!=expected or sha(pr)!=original_profile:
                raise RuntimeError("Нативный экспорт не подтвердил завершение и неизменность источника: marker="+str("SPURV_SHAFT_PDF_DONE" in proc.stdout)+", file="+str(out.is_file())+", native_same="+str(sha(model)==expected)+", profile_same="+str(sha(pr)==original_profile)+", phases="+proc.stdout[-700:])
            # Full final PDF verification, not just magic/size. Even when the
            # process returns success, semantic/geometry failures are final.
            from runpy import run_path
            run_path(str(worker.with_name("shaft_pdf.py")))["verify"](out,json.loads(pr.read_text(encoding="utf-8")))
            verified=sha(out)
            shutil.copyfile(out,pdf)
            if sha(pdf)!=verified or sha(native)!=expected:
                raise RuntimeError("Нативный PDF или FCStd изменился после проверки.")
            result.append({"attempt":attempt,"status":"verified","seconds":round(time.monotonic()-t,3),"phase_log":proc.stdout[-700:]})
            return {"attempts":result,"limit_attempts":max_attempts,"budget_seconds":deadline_seconds,
                    "per_attempt_seconds":per_try,"verified_pdf_sha256":verified}
    raise RuntimeError("Нативный shaft PDF не экспортирован за ограниченное число попыток: "+json.dumps(result,ensure_ascii=False))
