"""Синтетические регрессии общего шлюза и журналы реального учебного комплекта."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from cross_channel_sheet import audit
from feature_coverage_gate import compare

p = ROOT/"examples/cross-channel"
step, pdf = p/"block.step", p/"drawing.pdf"
passport = p/"requirements.json"
req = json.loads(passport.read_text())
digest = lambda target: sha256(target.read_bytes()).hexdigest()
run = subprocess.run(["/usr/bin/python3", str(ROOT/"scripts/cross_channel_geometry.py"),
                      str(step), str(p/"requirements.json"),
                      "--freecad-lib", sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib"],
                     check=True, capture_output=True, text=True)
g = json.loads(run.stdout); d = audit(pdf, g, req)
assert g["pairs"] == d["pairs"] == [["Г1","В1"]]
assert g["brep_delta_mm3"] == [0,0] and d["verified_cells"] == 28
meta = {"revision":req["revision"],"step_sha256":req["step_sha256"],"requirements_sha256":digest(passport)}
features = [{"id":x["id"], "kind":"port"} for x in req["ports"]]
relations = [
    {"id":"R1","kind":"connected","members":["Г1","В1"]},
    {"id":"R2","kind":"isolated","members":["Г2","В2"]},
]
inventory = dict(meta,features=features,relations=relations,features_reviewed=True,relations_reviewed=True)
checks = [dict(x,members=[x["id"]]) for x in features]+relations
cad = dict(meta, checks=[dict(x,status="pass",evidence="STEP СПУРВ.0044: BRep, устья и полости") for x in checks])
paper = dict(meta,pdf_sha256=d["pdf_sha256"],checks=[
    dict(x,status="pass",evidence="PDF СПУРВ.0044: адресные ячейки, разрезы и выноски") for x in checks])

def check(a=inventory,b=cad,c=paper):
    return compare(a,b,c,step_sha256=digest(step),pdf_sha256=digest(pdf),requirements_sha256=digest(passport))

def edit(f,side,reason):
    a,b,c=deepcopy((inventory,cad,paper));f([a,b,c][side])
    v=check(a,b,c)
    assert v["result"]=="manual" and any(x["reason"]==reason for x in v["blockers"]),v

assert check()=={"result":"declared_inventory_checked","features":4,"relations":2,"blockers":[],"release_allowed":False}
edit(lambda v:v.update(relations_reviewed=False),0,"relation_inventory_not_confirmed")
edit(lambda v:v.update(features_reviewed=False),0,"feature_inventory_not_confirmed")
edit(lambda v:v["features"].append({"id":"U","kind":None}),0,"unidentified_feature")
edit(lambda v:v["checks"].pop(),2,"missing_observation")
edit(lambda v:v["checks"][0].update(members=["Г2"]),2,"wrong_target")
edit(lambda v:v["checks"][-1].update(members=["В2","Г2"]),1,"wrong_target")
edit(lambda v:v["checks"][-1].update(kind="connected"),1,"wrong_target")
edit(lambda v:v["checks"][-1].update(evidence=""),1,"missing_evidence")
edit(lambda v:v["checks"][-1].update(status="manual"),2,"manual")
edit(lambda v:v.pop("requirements_sha256"),1,"requirements_link_missing")
edit(lambda v:v["checks"].append(dict(v["checks"][0],id="extra")),1,"unexpected_observation")
for changed, phrase in ((dict(paper,revision="02"),"Ревизия"),(dict(paper,pdf_sha256="0"*64),"байты"),
    (dict(paper,checks=paper["checks"]+[paper["checks"][0]]),"повторный")):
    try: check(c=changed)
    except ValueError as exc: assert phrase in str(exc),exc
    else: raise AssertionError(phrase)

# Проверяем коды возврата по внешнему входу, а не только вызов функции.
with tempfile.TemporaryDirectory() as work:
    files=[Path(work)/(x+".json") for x in ("inventory","cad","pdf")]
    for f,value in zip(files,(inventory,cad,paper)):
        f.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8")
    cmd=[sys.executable,str(ROOT/"scripts/feature_coverage_gate.py"),*map(str,files),str(step),str(pdf)]
    def cli(*args):
        return subprocess.run([*cmd,*map(str,args)],capture_output=True,text=True)
    no_passport = cli()
    assert no_passport.returncode==1 and "requirements_file_missing" in no_passport.stdout
    current = cli("--requirements",passport)
    assert current.returncode==0,current.stderr
    changed = Path(work)/"changed_requirements.json"
    changed.write_text(json.dumps(dict(req,roughness_general_um=3.2),ensure_ascii=False),encoding="utf-8")
    stale = cli("--requirements",changed)
    assert stale.returncode==2 and "паспорту требований" in stale.stderr
    # Даже если обновили ведомость и отчёт STEP, прежний PDF-отчёт не годится.
    for f,value in zip(files[:2],(inventory,cad)):
        f.write_text(json.dumps(dict(value,requirements_sha256=digest(changed))),encoding="utf-8")
    one_stale = cli("--requirements",changed)
    assert one_stale.returncode==2 and "pdf:" in one_stale.stderr
    try:audit(pdf,g,dict(req,roughness_general_um=3.2))
    except ValueError as exc:assert "HYDRO_REQUIREMENTS" in str(exc)
    else:raise AssertionError("Старый лист принят по новому Ra.")
    for f,value in zip(files,(inventory,cad,paper)):
        f.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8")
    assert cli("--requirements",passport).returncode==0
    files[0].write_text(json.dumps(dict(inventory,relations_reviewed=False)),encoding="utf-8")
    assert cli("--requirements",passport).returncode==1
    files[1].write_text(json.dumps(dict(cad,revision="99")),encoding="utf-8")
    assert cli("--requirements",passport).returncode==2
print("Ведомость СПУРВ.0044: 4 признака, 2 связи. проверены связи, три кода CLI и подмена паспорта при том же STEP/PDF.")
