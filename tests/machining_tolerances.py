from decimal import Decimal
import json
from pathlib import Path
import runpy
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
m=runpy.run_path(str(root/"scripts/machining_tolerances.py"))
go=m["evaluate"]
rule={"standard":m["STD"],"class":"m","process":"metal_cutting"}
d={"kind":"chamfer_height","role":"working","nominal":2}
def inside(obs,r):return Decimal(r["min"])<=Decimal(obs)<=Decimal(r["max"])
assert go(d)["source"]=="unverified_general"
assert go(d,{**rule,"process":"casting"})["source"]=="unverified_general"
assert go({**d,"role":"reference"},rule)=={"source":"not_applicable"}
assert go({**d,"nominal":".49"},rule)["source"].startswith("individual_required")
assert go({**d,"nominal":3},rule)["max"]=="3.2"
assert go({**d,"nominal":"3.01"},rule)["max"]=="3.51"
assert go({**d,"deviations":["-.03",".02"]},rule)["max"]=="2.02"
assert go({**d,"fit":"h7"},rule)["source"]=="fit_field"
assert inside("2.15",go(d,rule)) and not inside("2.15",go({**d,"kind":"linear"},rule))
a={"kind":"angle","role":"working","nominal":45,"short_side_mm":10}
assert inside("46",go(a,rule)) and not inside("46.1",go(a,rule))
assert go({**a,"short_side_mm":"10.001"},rule)["source"]=="unverified_short_side"
src=root/"examples/demo-pair/shaft"
r=json.loads((src/"report.json").read_text())
assert len(r["shaft"]["general_tolerance_checks"])==4
assert [x["result"]["table"] for x in r["shaft"]["general_tolerance_checks"]]==[2,3,2,3]
assert r["eskd_review"]["pdf_checks"]["general_tolerance_note"] is True
with tempfile.TemporaryDirectory() as work:
    wrong=Path(work)/"changed.pdf"
    with fitz.open(src/"drawing.pdf") as pdf:
        p=pdf[0]
        boxes=p.search_for("30893.1 - m")
        assert len(boxes)==1
        p.add_redact_annot(boxes[0],fill=(1,1,1))
        p.apply_redactions(graphics=0,text=0)
        pdf.save(wrong)
    try:m["verify_note"](wrong)
    except RuntimeError as err:assert "класс" in str(err)
    else:raise AssertionError("Потеря общей оговорки не обнаружена.")
print("PASS: отдельные интервалы фасок/углов, приоритет индивидуального допуска и утрата оговорки в PDF.")
