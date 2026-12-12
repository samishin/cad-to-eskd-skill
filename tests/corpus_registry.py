"""Ошибки при учёте пакета не прибавляют чертежи к счётчику."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import shutil
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from verify_corpus import validate
m=json.loads((root/"examples/corpus-v1.json").read_text())
def identifiers(data):
    return [row["id"] for row in data["sheets"]]

def check_order(data,base):
    assert [row["id"] for row in validate(data,base)]==identifiers(data)

check_order(m,root)
# Подтверждаем, что не зависит ни от размера реестра, ни от порядка новых записей.
check_order(m|{"sheets":m["sheets"][:1]},root)
check_order(m|{"sheets":m["sheets"][::-1]},root)

def rejects(registry,base,key):
    try:validate(registry,base)
    except ValueError as exc:assert key in str(exc),exc
    else:raise AssertionError(key)

def change_and_try(fields,key):
    data=deepcopy(m);data["sheets"][0].update(fields)
    rejects(data,root,key)

rejects(m|{"sheets":[]},root,"непустой список")
change_and_try({"step":"../some.step"},"Недопустимый путь")
change_and_try({"status":"production"},"учебные профили")
data=deepcopy(m)
data["sheets"].append({**data["sheets"][0],"id":"Другой номер на том же STEP"})
rejects(data,root,"дважды")
with tempfile.TemporaryDirectory() as work:
    w=Path(work)
    for row in m["sheets"]:
        for k in ("pdf","step","requirements"):
            p=w/row[k];p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/row[k],p)
    check_order(m,w)
    p=w/m["sheets"][0]["pdf"];p.write_bytes(p.read_bytes()+b"\n")
    rejects(m,w,"изменились байты pdf")
print("PASS: полный реестр, одна запись и обратный порядок приняты; пустой реестр, подмена PDF, повтор STEP, выход из пакета и ложный выпуск отклонены.")
