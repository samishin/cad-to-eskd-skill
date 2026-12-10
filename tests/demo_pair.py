"""Приёмка двух новых авторских примеров, включая конечные PDF."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import zipfile
from xml.etree import ElementTree as ET

root=Path(__file__).resolve().parents[1]
src=root/"examples/demo-pair"
sys.path.insert(0,sys.argv[1])
import FreeCAD
import Part
sys.path.insert(0,str(root/"scripts"))
from housing_sheet import plan
from shaft_pdf import verify

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

reports={}
for key in ("shaft","housing"):
    report=json.loads((src/key/"report.json").read_text(encoding="utf-8"))
    data=json.loads((src/(key+".json")).read_text(encoding="utf-8"))
    assert report["source_sha256"]==data["step_sha256"]==digest(src/(key+".step"))
    p=src/key/"drawing.pdf"
    sheet=src/key/"drawing.FCStd"
    assert report["output_sha256"]["drawing.pdf"]==digest(p)
    assert report["output_sha256"]["drawing.FCStd"]==digest(sheet)
    with zipfile.ZipFile(sheet) as package:
        xml=ET.fromstring(package.read("Document.xml"))
    assert sum(o.get("type")=="TechDraw::DrawPage" for o in xml.findall("./Objects/Object"))==1
    assert report["eskd_review"]["release_allowed"] is False
    reports[key]=report[key]
s=reports["shaft"]
assert [r["diameter"] for r in s["segments"] if r["kind"]=="cylinder"]==[38,48,42,56,40]
assert verify(src/"shaft/drawing.pdf",s)["checked_dimension_count"]==12
h=reports["housing"]
assert h["one_sheet"]["format"]=="A2" and plan(h)["format"]=="A2"
assert plan({**h,"gabarit_mm":[139,92,56]})["format"]=="A1"
assert plan({**h,"gabarit_mm":[138,93,56]})["format"]=="A1"
assert h["holes"][1]["stages"][0]["target"]==4 and "end" not in h["holes"][1]["stages"][0]
verify_housing=runpy.run_path(str(root/"scripts/housing.py"))["verify_pdf"]
verify_housing(src/"housing/drawing.pdf",h)
assert h["pdf_checks"]["page_count"]==1
body=Part.read(str(src/"housing.step")); V=FreeCAD.Vector
# В точке между входом и сквозной магистралью нет материала; сбоку от входа есть.
assert not body.isInside(V(73,24,26),1e-6,False)
assert body.isInside(V(78,24,26),1e-6,False)
print("PASS: A4 и A2 по одному листу; проверены PDF, FCStd, связь STEP и границы перехода на A1.")
