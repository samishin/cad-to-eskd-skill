"""Приёмка: PDF и нативный чертёж одного корпуса, формат A2/A1 и отказ."""
from copy import deepcopy
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

sys.path.insert(0,sys.argv[1])
import FreeCAD as App
import FreeCADGui as Gui
import Part
for p in (Path(App.getResourceDir())/"Mod").iterdir():
    if p.is_dir():
        sys.path.append(str(p))
Gui.showMainWindow()
base=Path(__file__).resolve().parents[1]
generate=runpy.run_path(str(base/"scripts/step_draft.FCMacro"))["make_draft"]
backend=runpy.run_path(str(base/"scripts/housing.py"))
plan=runpy.run_path(str(base/"scripts/housing_sheet.py"))["plan"]
src=base/"examples/cross-drilled-housing.step"
d=json.loads((base/"examples/cross-drilled-housing-requirements.json").read_text(encoding="utf-8"))
V=App.Vector

def count_native(path):
    with zipfile.ZipFile(path) as a:
        doc=ET.fromstring(a.read("Document.xml"))
    return len([obj for obj in doc.findall("./Objects/Object") if obj.get("type")=="TechDraw::DrawPage"])

def verify():
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        pdf=root/"a2"/"drawing.pdf"
        g=generate(src,root/"a2",declared=d,housing=True,one_sheet=True)["housing"]
        assert g["one_sheet"]["format"]=="A2" and g["pdf_checks"]["page_count"]==1
        assert count_native(pdf.with_suffix(".FCStd"))==1
        assert {k for f in g["faces"] for k in f["numbers"]}=={1,2,3,4,5}
        assert g["section"]["page"]==1 and len(g["section"]["surface_marks"])==2
        inline=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],encoding="utf-8")
        for value in ("120","54","90","1:1"):
            assert value in inline
        print("PASS: A2 PDF и FCStd имеют по одному листу; габариты, пять устьев, разрез и шероховатость на месте.")
        for mode,phrase in (("cell","ячейка"),("label","зоне листа"),("format","Размер листа")):
            damaged=deepcopy(g)
            if mode=="cell":
                damaged["faces"][0]["cells"][-1]["text"]="В канал 4"
            elif mode=="label":
                damaged["one_sheet"]["labels"][0]["text"]="В"
            else:
                damaged["one_sheet"]["width"]=595
            try:
                backend["verify_pdf"](pdf,damaged)
            except RuntimeError as err:
                assert phrase in str(err),err
            else:
                raise AssertionError(mode)
        print("PASS: ошибка ячейки, потеря обозначения вида и неправильный формат блокируют выдачу.")
        body=Part.makeBox(140,90,54).cut([
            Part.makeCylinder(12,140,V(0,38,24),V(1,0,0)),
            Part.makeCylinder(3.5,39,V(65,0,24),V(0,1,0)),
            Part.makeCylinder(5,21,V(35,67,54),V(0,0,-1)),
        ]).removeSplitter()
        wider=root/"wider.step"
        body.exportStep(str(wider))
        q=generate(wider,root/"a1",housing=True,one_sheet=True)["housing"]
        assert q["one_sheet"]["format"]=="A1" and q["pdf_checks"]["page_count"]==1
        assert q["section"]["surface_marks"]==[] and count_native(root/"a1"/"drawing.FCStd")==1
        print("PASS: широкий корпус переходит на A1, сохраняя один PDF и один редактируемый лист.")
        scaled=deepcopy(q)
        scaled["gabarit_mm"][0]=400
        try:
            plan(scaled)
        except ValueError as err:
            assert "один лист" in str(err).lower()
        else:
            raise AssertionError("Недопустимый габарит разрешён.")
        print("PASS: заведомо не помещающийся корпус не переносится на несколько листов.")
        solid=Part.makeBox(100,72,48).cut(Part.makeCylinder(4,8,V(15,18,48),V(0,0,-1)))
        bare=root/"no-section.step"
        solid.exportStep(str(bare))
        g=generate(bare,root/"no-section",housing=True,one_sheet=True)["housing"]
        assert g["pdf_checks"]["page_count"]==1 and "section" not in g
        print("PASS: несуществующий разрез не добавляется ради заполнения листа.")

verify()
