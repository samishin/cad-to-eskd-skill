"""Приёмка на настоящем STEP, включая проверку векторного PDF через Poppler."""
import json
import math
import time
from xml.etree import ElementTree as ET
import re
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
library = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(library))
import FreeCAD as App
import Part
import FreeCADGui as Gui
for mod in (Path(App.getResourceDir()) / "Mod").glob("*"):
    if mod.is_dir():
        sys.path.append(str(mod))
Gui.showMainWindow()
import TechDrawGui


def pdf_svg(pdf):
    svg = pdf.with_suffix(".svg")
    subprocess.run(["pdftocairo", "-svg", str(pdf), str(svg)], check=True)
    return svg.read_text()


def leader_tips(svg):
    out = []
    for path in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}path"):
        if path.get("stroke-width") != "0.35" or not path.get("transform"):
            continue
        coords = path.get("d", "").split()
        if len(coords) != 15 or coords[0::3] != ["M", "L", "L", "M", "L"]:
            continue
        if not (abs(float(coords[1])) < .01 and abs(float(coords[2])) < .01
                and math.isclose(abs(float(coords[7])), 23, abs_tol=.01)):
            continue
        matrix = [float(t) for t in path.get("transform")[7:-1].split(",")]
        out.append((matrix[4] + matrix[0] * float(coords[1]), matrix[5] + matrix[3] * float(coords[2])))
    return sorted(out)


def assert_tips(svg, expected_mm):
    actual = leader_tips(svg)
    expected = sorted((x * 595 / 210, (297 - y) * 842 / 297) for x, y in expected_mm)
    assert len(actual) == len(expected), (actual, expected)
    for (ax, ay), (ex, ey) in zip(actual, expected):
        assert abs(ax-ex) < 1.65 and abs(ay-ey) < .35, (actual, expected)

v = App.Vector
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    body = (Part.makeCylinder(55, 36, v(0, 0, 0), v(1, 0, 0))
            .cut(Part.makeCylinder(20, 36, v(0, 0, 0), v(1, 0, 0)))
            .cut(Part.makeCylinder(30, 8, v(0, 0, 0), v(1, 0, 0))))
    # Независимый эталон площади: пересечение тела с плоскостью через ось.
    plane = Part.Face(Part.makePolygon([v(-5, 0, -60), v(41, 0, -60),
                                        v(41, 0, 60), v(-5, 0, 60), v(-5, 0, -60)]))
    assert sorted(round(f.Area, 6) for f in body.common(plane).Faces) == [1180., 1180.]
    source = path / "втулка.step"
    body.exportStep(str(source))
    mirrored = path / "разворот.step"
    body.rotate(v(0, 0, 0), v(0, 0, 1), 180)
    body.translate(v(100, 17, -30))
    body.exportStep(str(mirrored))
    requirements = path / "input.json"
    requirements.write_text(json.dumps({"source": "Синтетический эталон", "designation": "СПУРВ.0001",
                                         "material": "Сталь 45 ГОСТ 1050-2013", "title": "Втулка", "bore_fit": "H7", "bore_ra_um": 1.6, "counterbore_rz_um": 12.5}),
                            encoding="utf-8")

    def run(src, name, y, *parameters):
        dest = path / name
        command = [sys.executable, str(root / "scripts" / "run_freecad.py"), str(src), str(dest),
                   "--freecad-lib", str(library), "--section-y", str(y), "--bushing", *parameters]
        result = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=30)
        return dest, result

    for name, src, y, extra, side in [
        ("без", source, 0, [], "xmin"),
        ("с", source, 0, ["--requirements", str(requirements)], "xmin"),
        ("разворот", mirrored, 17, ["--requirements", str(requirements)], "xmax"),
    ]:
        dest, result = run(src, name, y, *extra)
        assert result.returncode == 0, result.stderr
        report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
        assert report["section_y_mm"] == y and report["visible_edges"]["SectionAA"] > 0
        assert set(report["visible_edges"]) == {"Right","Top","SectionAA"}
        axes=report["bushing"]["end_view_centerlines"]
        assert axes["pdf_check"]["raster_verified"]
        assert .2 <= axes["pdf_check"]["actual_paper_stroke_width_mm"] <= .3
        assert report["bushing"]["counterbore_end"] == side
        assert report["bushing"]["nominals_mm"] == (
            {"OuterDiameter": 110, "BoreDiameter": 40, "CounterboreDiameter": 60,
             "OverallLength": 36, "CounterboreDepth": 8})
        sign = 1 if side == "xmin" else -1
        marks = report["bushing"]["surface_marks"]
        expected_rel = [(sign * 4, 20), (-sign * 14, -30)] if extra else []
        assert [tuple(x["tip_in_view_mm"]) for x in marks] == expected_rel
        expected_page = [(75 + x / 2, 124 + y / 2) for x, y in expected_rel]
        pdf = dest / "drawing.pdf"
        rendered = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True,
                                  encoding="utf-8", check=True)
        assert "Syntax Error" not in rendered.stderr
        assert all(t in rendered.stdout for t in ("А–А", "⌀110", "⌀60", "⌀40", "36", "8"))
        for value in ("H7", "Ra 1,6", "Rz 12,5", "СПУРВ.0001", "Втулка", "Сталь 45 ГОСТ 1050-2013"):
            assert (value in rendered.stdout) == bool(extra), (value, rendered.stdout)
        assert all(t in rendered.stdout for t in ("Масштаб", "Листов", "1:2"))
        bbox = subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"], encoding="utf-8")
        words = list(ET.fromstring(bbox).iter("{http://www.w3.org/1999/xhtml}word"))
        # В графе «Листов» справа есть 1; в графе «Лист» левее числа нет.
        numbers = [w for w in words if w.text == "1"
                   and 263 < float(w.get("yMin")) * 297 / 842 < 273]
        assert len(numbers) == 1 and 187 < float(numbers[0].get("xMin")) * 210 / 595 < 203
        assert ("material" in report["missing"]) != bool(extra)
        svg = pdf_svg(pdf)
        assert_tips(svg, expected_page)
        # Два ветвящихся знака с длинной ножкой под 60°, отдельно от наконечников.
        sign_count = 0
        for line in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}path"):
            a = line.get("d", "").split()
            if line.get("stroke-width") != "0.35" or len(a) != 9 or a[0::3] != ["M", "L", "L"]:
                continue
            assert math.isclose(math.degrees(math.atan2(float(a[5]) - float(a[8]), float(a[7]) - float(a[4]))),
                                60, abs_tol=.1)
            sign_count += 1
        assert sign_count == len(expected_rel)
        colors = re.findall(r"rgb\(([^)]*)\)", svg)
        assert colors and all(len(set(map(str.strip, c.split(",")))) == 1 for c in colors), (name, set(colors))
        visible = subprocess.check_output(["pdfimages", "-list", str(pdf)], encoding="utf-8")
        assert len(visible.splitlines()) == 2, "Ожидаем векторный PDF"
        # Проверяем после повторного открытия, что это размеры, а не надписи поверх листа.
        doc = App.openDocument(str(dest / "drawing.FCStd"))
        assert doc.SectionAA.BaseView.Name == "Top"
        assert doc.SectionAA.SectionOrigin.y == y and doc.SectionAA.SectionSymbol == "А"
        assert len(doc.BoreDiameter.References2D[0][1]) == 2
        assert ("H7" in doc.BoreDiameter.FormatSpec) == bool(extra)
        assert (doc.getObject("BoreRoughness") is not None) == bool(extra)
        assert (doc.getObject("CounterboreRoughness") is not None) == bool(extra)
        if extra:
            assert doc.BoreRoughnessText.Text == ["Ra 1,6"]
            assert doc.CounterboreRoughnessText.Text == ["Rz 12,5"]
            assert doc.FieldMaterial.Text == ["Сталь 45 ГОСТ 1050-2013"]
            assert doc.FieldTitle.Text == ["Втулка"]
            doc.FieldTitle.Text = ["Втулка пробная"]
        else:
            assert not any(doc.FieldTitle.Text) and not any(doc.FieldMaterial.Text)
        assert doc.getObject("Front") is None
        assert doc.BushingEndAxes.X.Value == doc.Right.X.Value and doc.BushingEndAxes.Y.Value == doc.Right.Y.Value
        assert len([item for item in doc.DraftPage.Views if item.TypeId == "TechDraw::DrawViewSymbol"
                    and item.Name != "BushingEndAxes"]) == len(expected_rel)
        if extra:
            doc.SectionAA.X = 87
            doc.SectionAA.Y = 129
            doc.Right.X = 60
            doc.Right.Y = 215
            doc.recompute()
            updated = dest / "moved.FCStd"
            doc.saveAs(str(updated))
            App.closeDocument(doc.Name)
            doc = App.openDocument(str(updated))
            doc.recompute()
            doc.DraftPage.ViewObject.show()
            for _ in range(12):
                Gui.updateGui()
                time.sleep(.025)
            moved = dest / "moved.pdf"
            TechDrawGui.exportPageAsPdf(doc.DraftPage, str(moved))
            assert_tips(pdf_svg(moved), [(x+12, y+5) for x, y in expected_page])
            import runpy
            verify_axes=runpy.run_path(str(root/"scripts"/"bushing_pdf.py"))["verify_axes"]
            center=[doc.Right.X.Value,297-doc.Right.Y.Value]
            assert math.dist(center,axes["center_page_mm_top"])>2,center
            assert verify_axes(moved,{**axes,"center_page_mm_top":center})["raster_verified"]
            assert doc.FieldTitle.Text == ["Втулка пробная"]
            def bbox_text(file, words):
                xml = subprocess.check_output(["pdftotext", "-bbox", str(file), "-"], encoding="utf-8")
                ns = "{http://www.w3.org/1999/xhtml}"
                spans = [w for w in ET.fromstring(xml).iter(ns + "word") if w.text in words]
                return {w.text:(float(w.get("xMin")), float(w.get("yMin"))) for w in spans}
            before, after = (bbox_text(f, {"Ra", "Rz", "пробная"}) for f in (pdf, moved))
            assert "пробная" in after and "пробная" not in before
            for key in ("Ra", "Rz"):
                assert abs(after[key][0] - before[key][0] - 12 * 595 / 210) < 3.15, (key, before, after, doc.BoreRoughnessText.X.Value, doc.CounterboreRoughnessText.X.Value)
                assert abs(after[key][1] - before[key][1] + 5 * 842 / 297) < .35
        App.closeDocument(doc.Name)

    for name, y, msg in (("мимо", 90, "внутри габарита"), ("не через ось", 2, "через ось")):
        dest, result = run(source, name, y)
        assert result.returncode == 2 and msg in result.stderr and not dest.exists(), result.stderr
    requirements.write_text('{"bore_fit":"H7"}', encoding="utf-8")
    dest, result = run(source, "без-источника", 0, "--requirements", str(requirements))
    assert result.returncode == 2 and "нужен источник" in result.stderr and not dest.exists()
    requirements.write_text(json.dumps({"source": "Эталон", "title": "Ш" * 36}), encoding="utf-8")
    dest, result = run(source, "длинная-строка", 0, "--requirements", str(requirements))
    assert result.returncode == 2 and "не помещается на А4" in result.stderr and not dest.exists()
print("7 сценариев разреза прошли: с данными, без данных, разворот, четыре отказа.")
