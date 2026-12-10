"""Тесты комплекта: те же названия и числа не заменяют вхождения STEP."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import tempfile

base=Path(__file__).resolve().parents[1]
a=runpy.run_path(str(base/"scripts/assembly_cad.py"))
lib=Path(sys.argv[1])
V,P=a["setup"](lib)
import FreeCAD as App
import Import
step=base/"examples/roller-assembly.step"
req=step.with_suffix(".json")
manifest=json.loads(req.read_text(encoding="utf-8"))
expect=a["extract"](step,req,lib)
items=a["models"](V,P)
assert len(expect["instances"])==7 and len(expect["parts"])==5
assert [r["quantity"] for r in expect["parts"]]==[1,2,1,1,2]
print("PASS: семь CAD-вхождений соответствуют пяти позициям.")
def export(items,path):
    d=App.newDocument("TestAssembly")
    try:
        children=[]
        for i,_,shape in items:
            p=d.addObject("Part::Feature","Item");p.Shape=shape;children.append(p)
        d.recompute();Import.export(children,str(path))
    finally:App.closeDocument(d.Name)
with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    reversed_step=work/"reversed.step"
    cases=[("reversed",list(reversed(items))),("missing",items[:-1]),("duplicate",items[:-1]+[items[-2]])]
    for name,rows in cases:
        model=work/(name+".step")
        export(rows,model)
        data=deepcopy(manifest);data["step_sha256"]=a["sha"](model)
        input=work/(name+".json");input.write_text(json.dumps(data),encoding="utf-8")
        if name=="reversed":
            rebuilt=a["extract"](model,input,lib)
            assert rebuilt["instances"]==expect["instances"]
            print("PASS: обратный порядок тел STEP не переставляет позиции.")
        else:
            try:a["extract"](model,input,lib)
            except ValueError as e:
                assert ("тел" in str(e) if name=="missing" else "однозначное тело" in str(e)),e
            else:raise AssertionError(name)
            print(f"PASS: отклонён сценарий {name}, даже после пересчёта SHA-256.")
    for key in ("quantity","revision","roles"):
        m=deepcopy(manifest)
        if key=="quantity":m["parts"][-1]["quantity"]=1
        if key=="revision":m["revision"]="Учебная Б"
        if key=="roles":m["roles_confirmed"]={}
        target=work/(key+".json");target.write_text(json.dumps(m),encoding="utf-8")
        try:a["extract"](step,target,lib)
        except ValueError as e:
            hints={"quantity":"Количество","revision":"ревизии","roles":"Назначение"}
            assert hints[key] in str(e),e
        else:raise AssertionError(key)
        print(f"PASS: отклонено несовпадение {key}.")
