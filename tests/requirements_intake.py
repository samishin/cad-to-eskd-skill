"""Чужая ревизия и неизвестные требования не превращаются в успешный черновик."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile

base=Path(__file__).resolve().parents[1]
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("--freecad-lib",type=Path,required=True)
cli.add_argument("--cad-python",default="/usr/bin/python3")
args=cli.parse_args()
env={**os.environ,"QT_QPA_PLATFORM":"offscreen","PYTHONDONTWRITEBYTECODE":"1"}

def run(work,name,step,requirements,profile,phrase=None):
    req=work/(name+".json")
    req.write_text(json.dumps(requirements,ensure_ascii=False),encoding="utf-8")
    out=work/name
    cmd=[args.cad_python,str(base/"scripts"/profile),str(step)]
    if profile=="run_freecad.py":
        cmd += [str(out),"--shaft","--requirements",str(req)]
    else:
        cmd += [str(req),str(out)]
    cmd += ["--freecad-lib",str(args.freecad_lib)]
    process=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",env=env,timeout=60)
    if phrase is not None:
        assert process.returncode==2 and phrase in process.stderr,(name,process.returncode,process.stderr)
        assert not out.exists(),name
        return None
    assert process.returncode==0,(name,process.returncode,process.stderr)
    assert all((out/item).is_file() for item in ("drawing.pdf","drawing.FCStd","report.json")),name
    return json.loads((out/"report.json").read_text(encoding="utf-8"))

with tempfile.TemporaryDirectory(prefix="spurv-requirements-") as temporary:
    work=Path(temporary)
    shaft_step=base/"examples/stepped-shaft.step"
    shaft_req=json.loads((base/"examples/stepped-shaft-requirements.json").read_text(encoding="utf-8"))
    shaft_req.pop("shaft_fits")
    wrong_sha={**shaft_req,"step_sha256":"0"*64}
    run(work,"wrong-sha-no-fits",shaft_step,wrong_sha,"run_freecad.py","SHA-256")
    report=run(work,"shaft-no-fits",shaft_step,shaft_req,"run_freecad.py")
    assert report["source_sha256"]==shaft_req["step_sha256"]
    assert report["shaft"]["status"]=="verified_geometry"
    print("PASS: явный SHA-256 проверяется и без посадок; согласованный вал создаётся.",flush=True)

    step=base/"examples/gearbox-casting.step"
    manifest=json.loads((base/"examples/gearbox-casting.json").read_text(encoding="utf-8"))
    cases=[]
    bad=deepcopy(manifest)
    bad["geometric_controls"]=bad.pop("geometric_control")
    cases.append(("misspelled-controls",bad,"geometric_controls"))
    bad=deepcopy(manifest)
    bad["seats"][0]["upper_deviation_mm"]=0.1
    cases.append(("unknown-seat-field",bad,"Посадки"))
    bad=deepcopy(manifest)
    bad["geometric_control"]["tolerances"][0]["modifier"]="unknown"
    cases.append(("unknown-control-field",bad,"не поддерживается"))
    bad=deepcopy(manifest)
    bad["source"]="   "
    cases.append(("blank-source",bad,"source"))
    bad=deepcopy(manifest)
    bad["seats"][0]["x"]=float("nan")
    cases.append(("nonfinite-seat",bad,"конечными числами"))
    bad=deepcopy(manifest)
    bad["notes"]="Требование не является списком."
    cases.append(("notes-not-list",bad,"список"))
    bad=deepcopy(manifest)
    bad["geometric_control"]=None
    cases.append(("null-controls",bad,"geometric_control"))
    for name,bad,phrase in cases:
        run(work,name,step,bad,"run_gearbox.py",phrase)
    print("PASS: опечатка, неизвестные вложенные поля, пустой источник и некорректные типы отклонены до выдачи файлов.",flush=True)

    report=run(work,"gearbox",step,manifest,"run_gearbox.py")
    assert report["source_sha256"]==manifest["sha256"]
    assert report["pdf_checks"]["geometric_control"]["tolerance_frames"]==2
    assert report["pdf_checks"]["nominal_reconstruction"]["pdf_geometry_matches_step"]
    assert report["release"]["allowed"] is False
    print("PASS: штатный корпус сохраняет обе рамки допусков, геометрию PDF и комплект черновика.",flush=True)
