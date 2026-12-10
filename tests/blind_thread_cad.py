"""Подтверждённое назначение отверстия отделено от B-rep."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
import blind_thread_cad as a
lib=Path(sys.argv[1])
step=root/"examples/blind-thread-twins.step"
req=step.with_suffix(".json")
g=a.extract(step,req,lib)
assert g["symmetric_difference_mm3"]==0
i,j=g["holes"]
assert i["cylindrical_depth_mm"]==j["cylindrical_depth_mm"]==22
assert i["apex_depth_mm"]==j["apex_depth_mm"]==24.55366 and i["full_profile_mm"]==16
assert j["kind"]=="smooth_blind" and "designation" not in j
print("PASS: один STEP, одна и та же размерная геометрия, две разные функции.")
d=json.loads(req.read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as work:
    q=Path(work)/"requirements.json"
    changed=deepcopy(d);changed["holes"][0]["full_profile_mm"]=18
    q.write_text(json.dumps(changed,ensure_ascii=False),encoding="utf-8")
    new=a.extract(step,q,lib)
    assert new["section_xz_mm"]==g["section_xz_mm"] and new["holes"][0]["full_profile_mm"]==18
    for name in ("role","reference","depth","revision"):
        changed=deepcopy(d)
        if name=="role":changed["holes"][0]["kind"]="unknown"
        if name=="reference":changed["depth_origin"]="bottom_cone"
        if name=="depth":changed["holes"][0]["full_profile_mm"]=24.55366
        if name=="revision":changed["step_sha256"]="0"*64
        q.write_text(json.dumps(changed,ensure_ascii=False),encoding="utf-8")
        try:a.extract(step,q,lib)
        except ValueError:pass
        else:raise AssertionError(name)
print("PASS: новая длина возможна при полностью той же форме, а отсутствие роли, сбитая база, вершина вместо длины и подмена ревизии блокируются.")
