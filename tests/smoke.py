"""Дымовой тест с реальными STEP и повторным открытием FCStd. Нужен Poppler."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
library = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(library))
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Import

for mod in (Path(App.getResourceDir()) / "Mod").glob("*"):
    if mod.is_dir():
        sys.path.append(str(mod))
Gui.showMainWindow()
make_draft = runpy.run_path(str(root / "scripts" / "step_draft.FCMacro"))["make_draft"]


def must_reject(source, output, message):
    try:
        make_draft(source, output)
    except ValueError as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError("Неподдерживаемый вход принят")
    assert not output.exists()


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    v = App.Vector
    sleeve = Part.makeCylinder(20, 30).cut(Part.makeCylinder(10, 30))
    plate = Part.makeBox(62, 41, 12).cut(Part.makeCylinder(4, 8, v(15, 9, 4)))
    large = Part.makeBox(140, 80, 60)
    for name, shape, measured, scale in (
        ("втулка", sleeve, (40, 40, 30), 1),
        ("плита", plate, (62, 41, 12), 1),
        ("габарит", large, (140, 80, 60), 0.5),
    ):
        source, out = path / f"{name}.step", path / name
        shape.exportStep(str(source))
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        make_draft(source, out)
        assert digest == hashlib.sha256(source.read_bytes()).hexdigest()
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        assert report["aabb_mm"] == list(measured)
        assert report["scale"] == scale
        assert report["source_sha256"] == digest
        assert report["status"] == "draft_not_for_manufacturing"
        pdf = out / "drawing.pdf"
        info = subprocess.check_output(["pdfinfo", str(pdf)], text=True)
        assert "595 x 842 pts (A4)" in info
        assert next(row for row in info.splitlines() if row.startswith("Pages:")).split()[-1] == "1"
        images = subprocess.check_output(["pdfimages", "-list", str(pdf)], text=True)
        assert len(images.splitlines()) == 2, "На листе не должно быть растра"
        # Qt может переводить текст SVG в кривые, проверяем компоновку в нативном листе.
        doc = App.openDocument(str(out / "drawing.FCStd"))
        doc.recompute()
        assert len([v for v in doc.DraftPage.Views if v.TypeId == "TechDraw::DrawViewPart"]) == 3
        assert doc.FieldScale.Text == [f"1:{1 / scale:g}"]
        assert doc.FieldSheetTotal.Text == ["1"]
        assert not any(doc.FieldMaterial.Text) and not any(doc.FieldDesignation.Text)
        assert doc.Right.X.Value < doc.Front.X.Value
        assert doc.Top.X.Value == doc.Front.X.Value and doc.Top.Y.Value < doc.Front.Y.Value
        bounds = doc.ImportedSolid.Shape.BoundBox
        assert all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(
            (bounds.XLength, bounds.YLength, bounds.ZLength), measured))
        if name == "втулка":
            radii = sorted({round(f.Surface.Radius, 6) for f in doc.ImportedSolid.Shape.Faces
                            if isinstance(f.Surface, Part.Cylinder)})
            assert radii == [10, 20]
        App.closeDocument(doc.Name)
        assert min(report["visible_edges"].values()) > 0
        try:
            make_draft(source, out)
        except ValueError as exc:
            assert "уже существует" in str(exc)
        else:
            raise AssertionError("Существующая папка перезаписана")

    doc = App.newDocument("TwoParts")
    a = doc.addObject("Part::Feature", "One")
    b = doc.addObject("Part::Feature", "Two")
    a.Shape = sleeve
    b.Shape = plate.translated(v(120, 0, 0))
    doc.recompute()
    source = path / "assembly.step"
    Import.export([a, b], str(source))
    App.closeDocument(doc.Name)
    assert source.is_file()
    must_reject(source, path / "assembly", "несколько тел")
    must_reject(path / "missing.step", path / "missing", "существующий файл")
    broken = path / "broken.step"
    broken.write_text("not a STEP", encoding="ascii")
    try:
        make_draft(broken, path / "broken")
    except (OSError, RuntimeError, ValueError):
        assert not (path / "broken").exists()
    else:
        raise AssertionError("Битый STEP принят")
print("6 сценариев прошли: втулка, плита, масштаб 1:2, многотельный вход, отсутствующий и битый STEP; повторные записи запрещены.")
