"""Размеры читаются с реального PDF; подмена производственного статуса не проходит."""
import json
from pathlib import Path
import sys
import tempfile
import fitz
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/"scripts"))
from dimension_closure import solve,verify
from manufacturing_readiness import review

orig=base/"examples/rib-output/drawing.pdf"
r=verify(orig)
assert r["independent_nominals"]==10
assert r["dimensions_mm"]["upright_x1"]==110
assert r["dimensions_mm"]["rib_width"]==10
print("PASS: извлечены десять номиналов вместе с собственными размерными линиями.")
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    for name in ("missing94","misplaced94","different94","line_missing"):
        with fitz.open(orig) as pdf:
            p=pdf[0]
            box=p.search_for("94")[0]
            if name=="line_missing":
                u=72/25.4
                p.draw_rect(fitz.Rect(65*u,172.6*u,124*u,173.4*u),color=None,fill=(1,1,1))
            else:
                p.add_redact_annot(box,fill=(1,1,1))
                p.apply_redactions(graphics=0,text=0)
                if name=="different94":
                    p.insert_text(fitz.Point(box.x0,box.y1-3),"93",fontsize=9.5)
                if name=="misplaced94":
                    p.insert_text(fitz.Point(640,147),"94",fontsize=9.5)
            altered=root/(name+".pdf")
            pdf.save(altered)
        try:verify(altered)
        except ValueError as exc:
            assert ("не определяется однозначно" in str(exc) if name in ("missing94","misplaced94")
                    else "не совпало со своей размерной линией" in str(exc)),exc
        else:raise AssertionError(name)
        print(f"PASS: подмена {name} обнаружена.")
closure={"a":"rear","b":"xmax","mm":"10","id":"right_overhang"}
try:solve(r["constraints"]+[closure])
except ValueError as exc:assert "замкнутая" in str(exc)
else:raise AssertionError("Лишний рабочий размер замкнул цепь.")
assert solve(r["constraints"]+[{**closure,"reference":True}])==solve(r["constraints"])
try:solve(r["constraints"]+[dict(closure,mm="11")])
except ValueError as exc:assert "противоречивая" in str(exc)
else:raise AssertionError("Два рабочих номинала противоречат друг другу.")
print("PASS: рабочая цепь не замыкается; справочный 10 не добавляет ограничения.")
spec=json.loads((base/"examples/rib-manufacturing-evidence.json").read_text(encoding="utf-8"))
spec["general_tolerance"]={"standard":"ГОСТ 30893.1-2002","class":"m",
                          "source":"Тестовый лист, не КД","covered_dimensions":[x["id"] for x in r["constraints"]]}
unknown=review(r,spec)
cast=review(r,{**spec,"process":"casting"})
machined=review(r,{**spec,"process":"machining"})
for packet in (unknown,cast):
    assert not packet["release_allowed"] and len(packet["checks"][1]["missing"])==10
    assert "область применения" in packet["checks"][1]["reason"]
assert machined["checks"][1]["status"]=="review_required" and not machined["checks"][1]["missing"]
assert not machined["release_allowed"]
print("PASS: общий допуск не попадает из механической обработки на литьё и не даёт разрешение на выпуск.")
