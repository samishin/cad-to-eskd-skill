"""Приёмка переданного пакета на чистой копии, включая подмены файлов."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import hashlib

BASE=Path(__file__).resolve().parents[1]
def run(root,*flags,env=None):
    return subprocess.run([sys.executable,str(root/"scripts/check_bundle.py"),*flags],
                          capture_output=True,text=True,encoding="utf-8",timeout=30,env=env)
def write(path,payload):
    path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as work:
    root=Path(work)/BASE.name
    shutil.copytree(BASE,root,ignore=shutil.ignore_patterns("__pycache__"))
    bin_dir=Path(work)/"bin"
    bin_dir.mkdir()
    for name in ("pdftotext","pdftoppm"):
        stub=bin_dir/name
        stub.write_text("#!/bin/sh\necho 'Утилита вызвана до проверки зависимостей' >&2\nexit 99\n")
        stub.chmod(0o755)
    missing=run(root,env={**os.environ,"PATH":str(bin_dir)})
    assert missing.returncode==2 and "Не найден pdftocairo" in missing.stderr,missing.stderr
    assert "Утилита вызвана" not in missing.stderr,missing.stderr
    print("PASS: отсутствие pdftocairo диагностируется до обработки PDF.")
    result=run(root)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report["files_checked"]==34 and report["production_allowed"] is False
    print("PASS: чистая копия проверена без CAD и без сети.")
    future=run(root,"--as-of","2027-10-01")
    assert future.returncode==2 and "editions=unverified" in future.stderr,future.stderr
    print("PASS: более новая редакция не получает зачёт по старому протоколу.")
    m=root/"examples/gearbox-bundle.json"
    old=m.read_bytes()
    req=root/"examples/gearbox-casting.json"
    saved=req.read_bytes()
    req.write_bytes(saved+b"\n")
    bad=run(root)
    assert bad.returncode==2 and "Файл изменён или подменён" in bad.stderr,bad.stderr
    req.write_bytes(saved)
    print("PASS: даже незаметное изменение переданного файла обнаружено.")
    old_report=root/"examples/gearbox-output/report.json"
    payload=read(old_report)
    payload["release"]["allowed"]=True
    write(old_report,payload)
    manifest=read(m)
    manifest["sha256"]["generation"]=hashlib.sha256(old_report.read_bytes()).hexdigest()
    write(m,manifest)
    altered=run(root)
    assert altered.returncode==2 and "Протокол генерации не соответствует" in altered.stderr,altered.stderr
    print("PASS: подмена права на выпуск отклонена даже с пересчитанной суммой файла.")
