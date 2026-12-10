"""Приёмка зарегистрированных учебных листов из одного архива."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
ROUTES={"native_shaft","native_manifold","section_rib","flange","pocket","slotted_plate"}

def canonical(base,rel):
    if not isinstance(rel,str) or not rel.strip():
        raise ValueError("Пустой или нестроковый путь в реестре.")
    raw=Path(rel)
    if raw.is_absolute() or ".." in raw.parts:
        raise ValueError(f"Недопустимый путь реестра: {rel}")
    target=(base/raw).resolve()
    if not target.is_relative_to(base.resolve()) or not target.is_file():
        raise ValueError(f"Нет файла внутри пакета: {rel}")
    return target

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def validate(m,base):
    if set(m)!={"schema","target","sheets"} or m["schema"]!=1 or m["target"]!=500:
        raise ValueError("Неизвестный формат или цель реестра.")
    ids,steps,pdfs=set(),set(),set()
    resolved=[]
    for row in m["sheets"]:
        expected={"id","profile","step","pdf","requirements","cad_sha256","pdf_sha256","requirements_sha256","status"}
        if set(row)!=expected or row["profile"] not in ROUTES or row["status"]!="training":
            raise ValueError("В корпус принимаются только зарегистрированные учебные профили.")
        r={**row}
        for path,hsh,seen in (("step","cad_sha256",steps),("pdf","pdf_sha256",pdfs),("requirements","requirements_sha256",None)):
            r[path]=canonical(base,row[path])
            actual=digest(r[path])
            if row[hsh]!=actual:
                raise ValueError(f"{row['id']}: изменились байты {path}, нужна повторная приёмка.")
            if seen is not None:
                if actual in seen:raise ValueError("Один STEP или PDF зарегистрирован дважды.")
                seen.add(actual)
        if row["id"] in ids:raise ValueError("Повтор обозначения в реестре.")
        ids.add(row["id"])
        req=json.loads(r["requirements"].read_text())
        if row["cad_sha256"]!=req.get("step_sha256",req.get("sha256")):
            raise ValueError(f"{row['id']}: требования ссылаются не на этот STEP.")
        if "designation" in req and row["id"]!=req["designation"]:
            raise ValueError("Обозначение в требованиях не совпадает с реестром.")
        # Узкие приёмщики связаны с этими путями, не подменять им файлы из соседней папки.
        if row["profile"]=="slotted_plate":
            key=r["step"].parent.name
            if key not in ("guide","seat","bridge"):
                raise ValueError("Нет приёмщика для этого слотового комплекта.")
            prefix="slots/"+key
            expected_pdf,expected_step,expected_req=(prefix+"/drawing.pdf",prefix+"/plate.step",prefix+"/requirements.json")
        else:
            prefix={"native_shaft":"demo-pair/shaft", "native_manifold":"demo-pair/housing",
                    "flange":"flange", "pocket":"pocket", "section_rib":"rib"}[row["profile"]]
            expected_pdf=(prefix+"/drawing.pdf" if prefix!="rib" else "rib-output/drawing.pdf")
            expected_step=(prefix+".step" if prefix.startswith("demo-pair") else
                           ("rib-bracket.step" if prefix=="rib" else prefix+"/"+prefix+".step"))
            expected_req=(prefix+".json" if prefix.startswith("demo-pair") else
                          ("rib-bracket.json" if prefix=="rib" else prefix+"/requirements.json"))
        if any(r[k]!=(base/"examples"/value).resolve() for k,value in
               (("pdf",expected_pdf),("step",expected_step),("requirements",expected_req))):
            raise ValueError("Этому приёмщику передан чужой пример.")
        resolved.append(r)
    return resolved

def checked(m,base,lib,cad_python):
    entries=validate(m,base)
    statuses={}
    def run(script,*arguments,interpreter=sys.executable):
        p=subprocess.run([interpreter,str(base/script),*map(str,arguments)],capture_output=True,text=True,timeout=100)
        if p.returncode:
            raise ValueError(f"Проверка {script} не пройдена: {(p.stdout+p.stderr)[-2300:]}")
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        for row in entries:
            kind=row["profile"]
            if kind not in statuses:
                if kind in {"native_shaft","native_manifold"}:
                    if not ({"native_shaft","native_manifold"} & statuses.keys()):
                        run("tests/demo_pair.py",lib,interpreter=cad_python)
                        run("tests/sheet_readability.py")
                    if kind=="native_manifold":run("tests/channel_pair_pdf.py",lib)
                elif kind=="section_rib":
                    run("scripts/rib_sheet_audit.py",row["pdf"])
                    run("scripts/dimension_closure.py",row["pdf"],"--out",w/"rib.json")
                    run("scripts/rebuild_rib_from_dimensions.py",w/"rib.json",row["step"],w/"rib-check",
                        "--freecad-lib",lib,interpreter=cad_python)
                elif kind in {"flange","pocket"}:
                    run(f"tests/{kind}.py",lib)
                elif kind=="slotted_plate":run("tests/slots.py",lib)
                statuses[kind]=True
    return {"target":m["target"],"verified_training_sheets":len(entries),
            "sheets":[{"id":r["id"],"profile":r["profile"],"pdf_sha256":r["pdf_sha256"]} for r in entries],
            "manufacturing_release_allowed":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--manifest",type=Path,default=ROOT/"examples/corpus-v1.json")
    cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--cad-python",default="/usr/bin/python3")
    p=cli.parse_args()
    try:out=checked(json.loads(p.manifest.read_text()),ROOT,p.freecad_lib,p.cad_python)
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired) as exc:cli.exit(2,f"Корпус не принят: {exc}\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
