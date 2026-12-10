"""Приёмка вала с пятью диаметрами, двумя фасками и канавкой."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,sys.argv[1])
import FreeCAD as App
import FreeCADGui as Gui
import Part

for p in (Path(App.getResourceDir()) / "Mod").iterdir():
    if p.is_dir():
        sys.path.append(str(p))
Gui.showMainWindow()
base = Path(__file__).resolve().parents[1]
generate = runpy.run_path(str(base / "scripts/step_draft.FCMacro"))["make_draft"]
shaft = runpy.run_path(str(base / "scripts/shaft.py"))
V = App.Vector

def make_shape():
    # 132 мм, шейки разного диаметра; между 42 и 47 мм кольцевая канавка.
    profile = [(0,0),(0,14),(2,16),(24.5,16),(24.5,22),(42,22),(42,19),
               (50,19),(50,26),(82,26),(82,18),(131,18),(132,17),(132,0),(0,0)]
    points = [V(x,0,z) for x,z in profile]
    return Part.Face(Part.makePolygon(points)).revolve(V(),V(1,0,0),360).removeSplitter()

def test(root):
    shape = make_shape()
    step = root / "stepped-shaft.step"
    shape.exportStep(str(step))
    digest = hashlib.sha256(step.read_bytes()).hexdigest()
    d = {"source":"Учебная КД rev A", "designation":"СПУРВ.0003", "title":"Вал ступенчатый",
         "material":"Сталь 40Х ГОСТ 4543-2016", "step_sha256":digest,"shaft_fits":{"D1":"h7","D5":"k6"}}
    (root/"stepped-shaft-requirements.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    out = root/"checked"
    r = generate(step,out,declared=d,shaft=True)
    s = r["shaft"]
    assert s["status"] == "verified_geometry",s
    assert [g["diameter"] for g in s["segments"] if g["kind"] == "cylinder"] == [32,44,38,52,36]
    assert [d["value"] for d in s["axial_chain"] if d["kind"] == "axial"] == [24.5,42,50,82,132]
    assert [d["value"] for d in s["axial_chain"] if d["kind"] == "chamfer45"] == [2,1]
    assert s["symmetric_difference_mm3"] <= 1e-5
    assert r["eskd_review"]["release_allowed"] is False
    assert r["eskd_review"]["pdf_checks"]["checked_dimension_count"] == 12
    assert r["output_sha256"]["drawing.pdf"] == hashlib.sha256((out/"drawing.pdf").read_bytes()).hexdigest()
    text = subprocess.check_output(["pdftotext","-layout",str(out/"drawing.pdf"),"-"],encoding="utf-8")
    assert "⌀32" in text and "h7" in text and "k6" in text and text.count("45°") == 2, text
    doc = App.openDocument(str(out/"drawing.FCStd"))
    doc.recompute()
    doc.DraftPage.ViewObject.show()
    deadline = time.monotonic() + 5
    while not doc.ShaftFront.getVisibleEdges():
        Gui.updateGui()
        assert time.monotonic() < deadline
        time.sleep(.025)
    doc.recompute()
    Gui.updateGui()
    assert [round(doc.getObject(x).getRawValue(),6) for x in ("D1","D2","D3","D4","D5")] == [32,44,38,52,36]
    App.closeDocument(doc.Name)
    assert "24,5" in text and "24.5" not in text
    print("PASS: пять диаметров, канавка, две фаски и незамкнутая цепь; FCStd и PDF совпали.")

    cycle = s["axial_chain"] + [{"from":24.5,"to":42.0,"value":17.5}]
    inc = s["axial_chain"][:-1]
    for chain, label in ((cycle,"замкнут"),(inc,"положение")):
        try:
            shaft["checked_chain"](s["stations"],chain)
        except shaft["UnresolvedShaft"] as exc:
            assert label in str(exc).lower(), str(exc)
        else:
            raise AssertionError("Цепь должна быть отклонена.")
    assert shaft["checked_chain"](s["stations"],s["axial_chain"] + [{"from":24.5,"to":42.0,"value":17.5,"reference":True}])
    print("PASS: замкнутая цепь и пропущенный переход отклонены; справочный размер не замыкает рабочую.")

    # Подмена ожидаемого номера, тест именно итогового а не нативного PDF.
    verify = runpy.run_path(str(base/"scripts/shaft_pdf.py"))["verify"]
    bad = deepcopy(s)
    bad["native_dimensions"][0]["nominal"] = 31
    try:
        verify(out/"drawing.pdf",bad)
    except RuntimeError as err:
        assert "PDF не сохранил размер" in str(err)
    else:
        raise AssertionError("Несовпадение PDF не обнаружено.")
    print("PASS: неверный/потерянный диаметр в PDF не проходит.")

    bad = deepcopy(s)
    bad["native_dimensions"][0]["nominal"], bad["native_dimensions"][1]["nominal"] = (
        bad["native_dimensions"][1]["nominal"], bad["native_dimensions"][0]["nominal"])
    try:
        verify(out/"drawing.pdf",bad)
    except RuntimeError as err:
        assert "позиции" in str(err)
    else:
        raise AssertionError("Перестановка диаметров не обнаружена.")
    print("PASS: перестановка чисел между шейками не проходит даже при том же наборе номиналов.")

    no_data = generate(step, root/"no-fits", shaft=True)
    no_fits = subprocess.check_output(["pdftotext","-layout",str(root/"no-fits/drawing.pdf"),"-"],encoding="utf-8")
    assert no_data["shaft"]["status"] == "verified_geometry" and "h7" not in no_fits and "k6" not in no_fits
    assert "Сталь 40Х" not in no_fits and "24,5" in no_fits
    print("PASS: геометрия без исходных требований не получает допуски и материал.")

    for name, requirements in [
        ("other-revision",{**d,"step_sha256":"0"*64}),
        ("other-surface",{**d,"shaft_fits":{"D8":"h7"}}),
        ("hole-fit",{**d,"shaft_fits":{"D1":"H7"}}),
    ]:
        try:
            generate(step,root/name,declared=requirements,shaft=True)
        except ValueError:
            assert not (root/name).exists()
        else:
            raise AssertionError(name)
    print("PASS: отклонены чужая ревизия, другая поверхность и поле допуска отверстия вместо вала.")

    bore = shape.cut(Part.makeCylinder(2,132,V(),V(1,0,0)))
    angle = shape.cut(Part.makeCylinder(3,40,V(63,0,40),V(0,0,-1)))
    for n, body in (("axial-bore",bore),("cross-drill",angle)):
        model = root/(n+".step")
        body.exportStep(str(model))
        result = generate(model,root/n,shaft=True)
        assert not result["eskd_review"]["release_allowed"] and result["shaft"]["status"] == "geometry_unresolved"
        assert not result["eskd_review"]["checked_subset"], result
    print("PASS: осевой канал и поперечное отверстие не замалчиваются.")

if len(sys.argv)>2:
    destination = Path(sys.argv[2]).resolve()
    destination.mkdir()
    test(destination)
else:
    with tempfile.TemporaryDirectory(prefix="spurv-shaft-") as tmp:
        test(Path(tmp))
