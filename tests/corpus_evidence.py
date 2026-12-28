"""Повторная приёмка читает выдаваемый PDF и актуальные требования."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("--freecad-lib",type=Path,required=True)
cli.add_argument("--cad-python",default="/usr/bin/python3")
args=cli.parse_args()
manifest=json.loads((root/"examples/corpus-v1.json").read_text())


def run(base,registry):
    path=base/"examples/corpus-evidence.json"
    path.write_text(json.dumps(registry,ensure_ascii=False),encoding="utf-8")
    return subprocess.run([sys.executable,str(base/"scripts/verify_corpus.py"),
        "--manifest",str(path),"--freecad-lib",str(args.freecad_lib.resolve()),
        "--cad-python",args.cad_python],capture_output=True,text=True,timeout=240)


def rejects(base,registry,message):
    result=run(base,registry)
    if result.returncode!=2 or message not in result.stderr+result.stdout:
        raise AssertionError((result.returncode,result.stdout,result.stderr))


with tempfile.TemporaryDirectory() as work:
    base=Path(work)/"corpus"
    shutil.copytree(root,base,ignore=shutil.ignore_patterns("__pycache__",".git"))
    registry=deepcopy(manifest)
    registry["sheets"]=[r for r in registry["sheets"] if r["profile"]=="slotted_plate"]
    row=next(r for r in registry["sheets"] if "/guide/" in r["pdf"])
    pdf=base/row["pdf"]
    original=pdf.read_bytes()
    with fitz.open(stream=original,filetype="pdf") as doc:
        page=doc[0]
        words=page.get_text()
        page.draw_rect(page.rect,color=None,fill=(1,1,1),overlay=True)
        if page.get_text()!=words:
            raise AssertionError("Подмена должна сохранить текстовый слой PDF.")
        pdf.write_bytes(doc.tobytes())
    row["pdf_sha256"]=sha256(pdf.read_bytes()).hexdigest()
    rejects(base,registry,"ожидалось видимое")
    pdf.write_bytes(original)
    print("PASS: белое перекрытие выдаваемого guide PDF отклонено при актуальном хеше реестра.")

    registry=deepcopy(manifest)
    registry["sheets"]=[r for r in registry["sheets"] if r["profile"]=="native_shaft"]
    row=registry["sheets"][0]
    req=base/row["requirements"]
    original=req.read_bytes()
    data=json.loads(original)
    if data["shaft_fits"]["D1"]!="h7":
        raise AssertionError("Эталон посадки D1 изменился.")
    data["shaft_fits"]["D1"]="h8"
    req.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
    row["requirements_sha256"]=sha256(req.read_bytes()).hexdigest()
    with fitz.open(base/row["pdf"]) as doc:
        text="\n".join(page.get_text() for page in doc)
    if "h7" not in text or "h8" in text:
        raise AssertionError("Регрессия должна проверять прежний PDF с h7.")
    rejects(base,registry,"Архив не совпадает с проверенным нативным протоколом")
    req.write_bytes(original)
    print("PASS: новые требования h8 и прежний PDF h7 отклонены при актуальном хеше реестра.")

    for field,message in (("geometry_mm","Не та геометрия учебного семейства"),
                          ("role","Функциональное назначение элемента не подтверждено"),
                          ("planes","параметры разрезов не соответствуют текущим требованиям")):
        registry=deepcopy(manifest)
        registry["sheets"]=[r for r in registry["sheets"] if r["profile"]=="section_rib"]
        row=registry["sheets"][0]
        req=base/row["requirements"]
        original=req.read_bytes()
        data=json.loads(original)
        if field=="geometry_mm":data[field]["length"]+=1
        elif field=="role":data[field]["long_axis"]="Y"
        else:data[field][1]["coordinate"]+=1
        req.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
        row["requirements_sha256"]=sha256(req.read_bytes()).hexdigest()
        rejects(base,registry,message)
        req.write_bytes(original)
        print(f"PASS: изменение {field} кронштейна со старым PDF отклонено при актуальном хеше реестра.")

    result=run(base,manifest)
    if result.returncode:
        raise AssertionError((result.returncode,result.stdout,result.stderr))
    accepted=json.loads(result.stdout)
    if (accepted["verified_training_sheets"]!=len(manifest["sheets"])
            or accepted["manufacturing_release_allowed"] is not False):
        raise AssertionError(accepted)
    print(f"PASS: штатный полный реестр — {accepted['verified_training_sheets']} проверенных учебных листов.")
