"""Приёмка поверхности базы, рамок PDF и отказа в производственной выдаче."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

base=Path(__file__).resolve().parents[1]
sys.path.insert(0,sys.argv[1])
import FreeCAD as App
import Part
kit=Path(sys.argv[2])
pdf=Path(sys.argv[3]) if len(sys.argv)>3 else kit/"drawing.pdf"
report=json.loads((kit/"report.json").read_text(encoding="utf-8"))
m=json.loads((base/"examples/gearbox-casting.json").read_text(encoding="utf-8"))
solid=Part.read(str(base/"examples/gearbox-casting.step")).Solids[0]
module=runpy.run_path(str(base/"scripts/gearbox_control.py"))
g=module["resolve"](solid,m["geometric_control"])
assert g["datums"][0]["feature"]=="left_foot_bottom"
assert g["faces"]["left_foot_bottom"]["outward"]==[0,0,-1]
assert g["faces"]["upper_flange_top"]["outward"]==[0,0,1]
print("PASS: независимые пробы подтвердили обе реальные плоскости STEP.",flush=True)
cases=[]
t=deepcopy(m["geometric_control"]); t["datums"][0]["feature"]="right_foot_bottom";cases.append(t)
t=deepcopy(m["geometric_control"]); t["tolerances"][0]["datums"]=["А"];cases.append(t)
t=deepcopy(m["geometric_control"]); t["tolerances"][1]["datums"]=[];cases.append(t)
t=deepcopy(m["geometric_control"]); t["tolerances"][0]["mm"]=0.0509;cases.append(t)
for i,t in enumerate(cases):
    try:module["resolve"](solid,t)
    except ValueError:pass
    else:raise AssertionError(i)
# Испорчена подошва только слева: 3 пробные точки больше не принадлежат одной плоскости.
damaged=solid.cut(Part.makeBox(20,25,1,App.Vector(45,55,0))).removeSplitter()
try:module["resolve"](damaged,m["geometric_control"])
except ValueError as exc:assert "left_foot_bottom" in str(exc)
else:raise AssertionError("Снятый участок подошвы не обнаружился.")
print("PASS: правая лапа, неверная ссылка на базу, округление и снятая часть подошвы отклонены.",flush=True)
control=report["geometry"]["geometric_control"]
module["audit_pdf"](pdf,control)
assert report["pdf_checks"]["geometric_control"]["tolerance_frames"]==2
for field in ("triangle","leader"):
    bad=deepcopy(control)
    if field=="triangle":
        bad["drawing"]["triangles"][0]=[[x+101,y] for x,y in bad["drawing"]["triangles"][0]]
    else:
        x,y=bad["drawing"]["parallelism_tip"]
        a,b=next((a,b) for a,b in bad["drawing"]["lines"] if [*a]==[x,y])
        index=bad["drawing"]["lines"].index([a,b])
        bad["drawing"]["lines"][index]=[[x+4,y],b]
    try:module["audit_pdf"](pdf,bad)
    except RuntimeError:pass
    else:raise AssertionError(f"PDF не отклонил сдвиг {field}.")
print("PASS: сохранённые цифры не маскируют сдвиг базы или выноски.",flush=True)
with tempfile.TemporaryDirectory() as root:
    out=Path(root)/"production"
    p=subprocess.run([sys.executable,str(base/"scripts/run_gearbox.py"),"input.step","source.json",
                      str(out),"--freecad-lib",sys.argv[1],"--for-production"],
                     capture_output=True,text=True,encoding="utf-8",timeout=10)
    assert p.returncode==3 and not out.exists() and "Выпуск заблокирован" in p.stderr,p
assert report["release"]["allowed"] is False
print("PASS: режим производственной выдачи не создаёт ни PDF, ни CAD.",flush=True)
