"""Проверка связанных требований и вывода сложного корпуса."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile
from copy import deepcopy
from xml.etree import ElementTree as ET
import zipfile

sys.path.insert(0,sys.argv[1])
import FreeCAD as A
import FreeCADGui as Gui
import Part
for p in (Path(A.getResourceDir())/"Mod").iterdir():
    if p.is_dir():sys.path.append(str(p))
Gui.showMainWindow()
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/"scripts"))
g=runpy.run_path(str(base/"scripts/gearbox.py"))
f=runpy.run_path(str(base/"scripts/gearbox_fixture.py"))
step=base/"examples/gearbox-casting.step"
d=json.loads((base/"examples/gearbox-casting.json").read_text(encoding="utf-8"))
body=Part.read(str(step))
check=g["analyze"](body,d,g["digest"](step))
assert check["faces"]>=100
assert check["cavity"]["x_mm"]==[36,243] and check["cavity"]["floor_z_mm"]==23
assert check["mounts"][9]==([36.,80.,140.,200.,244.],[24.,145.])
assert check["mounts"][16]==([9.,271.],[17.,153.])
print("PASS: учебная геометрия отливки в STEP, две пары посадок и 14 отверстий.",flush=True)
broken=f["shape"](depth_delta=2)
hole=f["shape"](flange_delta=2)
assert hole.isValid() and len(hole.Solids)==1
for shape,doc,sha,phrase in ((body,d,"0"*64,"не привязаны"),(broken,d,d["sha256"],"глубина"),
                              (hole,d,d["sha256"],"X=36 Y=24"),
                              (f["shape"](cavity_floor_delta=2),d,d["sha256"],"Полость: координаты"),
                              (body,{k:v for k,v in d.items() if k!="mount_requirements"},d["sha256"],"явно заданные"),
                              (body,{**d,"cut_step_x":91},d["sha256"],"Излом")):
    try:g["analyze"](shape,doc,sha)
    except ValueError as exc:assert phrase in str(exc),exc
    else:raise AssertionError(phrase)
print("PASS: хэш, глубина посадки, глубина крепёжного отверстия, отсутствие требований и неверный излом отклонены.",flush=True)
def inspect(dest,r):
    assert r["pdf_checks"]["pages"]==1 and r["pdf_checks"]["roughness_tips"]==2
    with zipfile.ZipFile(dest/"drawing.FCStd") as z:
        native=ET.fromstring(z.read("Document.xml"))
    types=[o.attrib["type"] for o in native.findall("./Objects/Object")]
    assert types.count("TechDraw::DrawPage")==1 and types.count("TechDraw::DrawComplexSection")==1
    assert any("глухие, глубина 13" in row[0] for row in r["verified_labels"])
    assert any("сквозные в лапах" in row[0] for row in r["verified_labels"])
    bad=deepcopy(r["verified_labels"])
    k=next(i for i,row in enumerate(bad) if row[0]=="⌀68 H7 (+0,030)")
    bad[k]=("⌀80 H7",*bad[k][1:])
    try:g["audit"](dest/"drawing.pdf",bad,r["geometry"])
    except RuntimeError as err:assert "⌀80 H7" in str(err)
    else:raise AssertionError("Не обнаружена подмена посадки.")

if len(sys.argv)>2:
    dest=Path(sys.argv[2])
    r=json.loads((dest/"report.json").read_text(encoding="utf-8"))
    inspect(dest,r)
    if len(sys.argv)>3:
        g["audit"](Path(sys.argv[3]),r["verified_labels"],r["geometry"])
        print("PASS: повторный экспорт после открытия FCStd сохранил формат, таблицу и Ra.",flush=True)
else:
    with tempfile.TemporaryDirectory() as work:
        dest=Path(work)/"out"
        inspect(dest,g["build"](step,d,dest))
print("PASS: нативный ступенчатый разрез и один лист; перестановка посадки в таблице не проходит.",flush=True)
