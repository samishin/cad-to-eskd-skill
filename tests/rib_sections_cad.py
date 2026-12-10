"""Проверка срезов CAD и отказа при неидентифицированном ребре."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import tempfile

base=Path(__file__).resolve().parents[1]
a=runpy.run_path(str(base/"scripts/rib_sections_cad.py"))
out=base/"examples/rib-bracket.step"
req=out.with_suffix(".json")
lib=Path(sys.argv[1])
m=json.loads(req.read_text(encoding="utf-8"))
g=a["extract"](out,req,lib)
s0,s1=g["sections"]
assert g["residual_mm3"]==0 and s0["areas_mm2"]["rib"]==1908.0 and s1["areas_mm2"]["rib"]==309.1667
assert s0["hatched"]==["body"] and s1["hatched"]==["union"]
assert s0["classification"]=="longitudinal" and s1["classification"]=="transverse"
print("PASS: обе секущие плоскости пересекают то же ребро, но наборы штриховки различаются.")
V,P=a["init"](lib)
with tempfile.TemporaryDirectory() as work:
    path=Path(work)/"requirements.json"
    changed=Path(work)/"changed.step"
    original=P.read(str(out))
    original.cut(P.makeBox(6,7,3,V(1,1,9))).exportStep(str(changed))
    for k in ("role","tangent","oblique","actual_model"):
        x=deepcopy(m)
        source=out
        if k=="role": del x["role"]
        if k=="tangent": x["planes"][0]["coordinate"]=35
        if k=="oblique":x["planes"][0]["normal"]="XY"
        if k=="actual_model":
            x["sha256"]=a["sha"](changed)
            source=changed
        path.write_text(json.dumps(x,ensure_ascii=False),encoding="utf-8")
        try:a["extract"](source,path,lib)
        except ValueError:pass
        else:raise AssertionError(k)
print("PASS: назначение ребра не угадывается; касательная, наклонная плоскость и изменённая форма отклонены.")
