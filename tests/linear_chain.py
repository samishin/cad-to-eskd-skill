"""Рабочая и справочная цепи, компенсация общих звеньев, границы допуска."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/linear_chain.py"
sys.path.insert(0,str(SCRIPT.parent))
from linear_chain import LinearChain, check_plan

source=ROOT/"examples/linear-chain.json"
plan=json.loads(source.read_text())
output=json.loads(subprocess.check_output([sys.executable,str(SCRIPT),str(source)],text=True))
span=output["derived"]["projection"]
assert span["limits_mm"]==[17.75,18.25] and span["nominal_mm"]==18
assert span["path"]==["plate","total"] and not output["release_allowed"]

for mutate, fragment in [
    (lambda x: x["dimensions"].pop(1), "не определяется однозначно"),
    (lambda x: x["dimensions"][-1].update(reference=False), "замкнутая"),
    (lambda x: x["dimensions"][-1].update(reference=False,mm=17), "противоречивая"),
    (lambda x: x["dimensions"][-1].update(mm=17), "справочный размер противоречит"),
    (lambda x: x["dimensions"][-1].update(deviations_mm=["-0.1","0.1"]), "справочный размер не задаёт"),
    (lambda x: x["origins"].append("shoulder"), "независимые системы"),
]:
    candidate=deepcopy(plan)
    mutate(candidate)
    try: check_plan(candidate)
    except ValueError as exc: assert fragment in str(exc), exc
    else: raise AssertionError(fragment)

candidate=deepcopy(plan)
candidate["dimensions"][1].pop("deviations_mm")
span=check_plan(candidate)["derived"]["projection"]
assert span["nominal_mm"]==18 and span["limits_mm"] is None and span["missing_deviations"]==["plate"]
shared=[
    dict(id="shared",a="rear",b="datum",mm="20"),
    dict(id="since",a="datum",b="near",mm="12",deviations_mm=["0","0.1"]),
    dict(id="until",a="datum",b="far",mm="22",deviations_mm=["-0.2","0.2"]),
]
c=LinearChain(shared,("rear",),("near","far"))
assert c.span("near","far")["limits_mm"]==[9.7,10.2]
assert c.span("far","near")["limits_mm"]==[-10.2,-9.7]
assert c.span("rear","far")["missing_deviations"]==["shared"]
print("PASS: независимые размеры, справочные замыкания и предельные цепи проверены.")
