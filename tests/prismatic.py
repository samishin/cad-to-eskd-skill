"""Приёмка сложной плиты с геометрией, отличной от исходной втулки."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

lib = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(lib))
import FreeCAD as App
import FreeCADGui as Gui
import Part

for module in (Path(App.getResourceDir()) / "Mod").iterdir():
    if module.is_dir():
        sys.path.append(str(module))
Gui.showMainWindow()
root = Path(__file__).resolve().parents[1]
macro = runpy.run_path(str(root / "scripts/step_draft.FCMacro"))
make = macro["make_draft"]
V = App.Vector

def plate():
    stock = Part.makeBox(100, 72, 20)
    through = Part.makeCylinder(4, 20, V(14, 53, 0))
    head = Part.makeCylinder(7, 4, V(14, 53, 16))
    hole = Part.makeCylinder(3.25, 12, V(83, 55, 8))
    pocket = Part.makeBox(34, 24, 6, V(40, 25, 14))
    floor = Part.makeCylinder(4, 5, V(57, 37, 9))
    bar = Part.makeBox(17, 7, 20, V(21, 12, 0))
    slot = bar.fuse([Part.makeCylinder(3.5, 20, V(x, 15.5, 0)) for x in (21,38)]).removeSplitter()
    return stock.cut([through, head, hole, pocket, floor, slot]).removeSplitter()

def examine(source, out, declared=None):
    before = source.read_bytes()
    report = make(source, out, declared=declared, prismatic=True)
    assert source.read_bytes() == before
    disk = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report == disk, (report, disk)
    return disk["prismatic"], disk

def step(shape, path):
    shape.exportStep(str(path))
    return path

def pdftotext(path):
    return subprocess.check_output(["pdftotext", "-layout", str(path), "-"], text=True, encoding="utf-8")

def main(path):
    complex_step = step(plate(), path / "complex-plate.step")
    # Отдельная привязка тестового требования к хешу экспортированного STEP.
    digest = hashlib.sha256(complex_step.read_bytes()).hexdigest()
    d = {"source":"Учебные требования", "designation":"СПУРВ.0002", "title":"Монтажная плита",
         "material":"Сталь 45 ГОСТ 1050-2013", "step_sha256":digest,
         "requirements":[{"target":"P1.2","text":"Поле допуска отверстия H7; Ra 1,6 мкм."},
                         {"target":"general","text":"Острые кромки притупить по согласованному заданию."}]}
    (path / "complex-requirements.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    g, doc = examine(complex_step, path / "result", d)
    assert g["status"] == "verified_geometry", g
    assert g["dimensions_mm"] == {"length_x":100.0,"length_y":72.0,"thickness_z":20.0}
    assert g["symmetric_difference_mm3"] <= 1e-5
    want = [
        ("P1", 1, "round", 14, 53, 0, 4), ("P1", 2, "round", 14, 53, 4, 20),
        ("P2", 1, "slot", 29.5, 15.5, 0, 20), ("P3", 1, "rectangle", 57, 37, 0, 6),
        ("P3", 2, "round", 57, 37, 6, 11), ("P4", 1, "round", 83, 55, 0, 12)]
    assert [(r["id"],r["stage"],r["kind"],r["x"],r["y"],r["from_top"],r["to_top"]) for r in g["features"]] == want, g
    assert g["features"][0]["diameter"] == 14 and g["features"][1]["diameter"] == 8
    assert g["features"][2]["width"] == 7 and g["features"][2]["length"] == 24 and g["features"][2]["end_radius"] == 3.5
    assert g["features"][3]["length_x"] == 34 and g["features"][3]["length_y"] == 24
    assert g["features"][4]["diameter"] == 8 and g["features"][5]["diameter"] == 6.5
    assert doc["sheet"]["fields"]["sheets"] == "3"
    assert doc["status"] == "draft_not_for_manufacturing"
    pdf = path / "result/drawing.pdf"
    pages = pdftotext(pdf).split("\f")
    assert len(pages) == 4 and not pages[-1].strip()
    for txt in ("P1.2", "P3.2", "29,5", "24 × 7 R3,5 X", "34 × 24", "⌀6,5", "100 × 72 × 20"):
        assert txt in pages[1], (txt,pages[1])
    assert "H7" not in pages[0] + pages[1] and "H7" in pages[2] and "Ra 1,6" in pages[2]
    raster_rows = subprocess.check_output(["pdfimages", "-list", str(pdf)], text=True, encoding="utf-8").splitlines()
    assert len(raster_rows) == 2, raster_rows
    native = App.openDocument(str(path / "result/drawing.FCStd"))
    assert [o.Name for o in native.Objects if o.TypeId == "TechDraw::DrawPage"] == ["DraftPage", "Table2", "Table3"]
    assert native.getObject("Cell1C0").Text == ["P1.1"]
    assert "P1</text>" in native.getObject("PositionMap").Symbol
    assert native.getObject("SectionAA") and g["section"]["through"] == "P1"
    assert all(txt in pages[0] for txt in ("100","72","20","А–А"))
    App.closeDocument(native.Name)
    print("PASS: сквозное с расточкой, глухое, карман с отверстием, паз; трёхлистовой векторный PDF и нативный лист.")

    forced_nominals, no_req = examine(complex_step, path / "without-req")
    assert g == forced_nominals
    assert no_req["sheet"]["fields"]["sheets"] == "2"
    assert "H7" not in pdftotext(path / "without-req/drawing.pdf")
    print("PASS: без источника и требований нет H7, Ra, материала и третьего листа.")

    shifted = plate()
    shifted.rotate(V(0,0,0), V(0,0,1), 90)
    shifted.translate(V(21, -19, 17))
    rot, _ = examine(step(shifted, path/"rotate.step"), path/"rotate")
    assert rot["status"] == "verified_geometry", rot
    assert rot["dimensions_mm"] == {"length_x":72.0,"length_y":100.0,"thickness_z":20.0}
    rot_slot = next(r for r in rot["features"] if r["kind"] == "slot")
    assert (rot_slot["x"],rot_slot["y"],rot_slot["direction"]) == (56.5,29.5,"Y"), rot_slot
    assert rot["datum_step_mm"] == [-51.0,-19.0,37.0], rot
    print("PASS: поворот 90° и перенос дают новые координаты и направление паза.")

    stock = Part.makeBox(100,72,20)
    shapes = [
        ("chamfer", stock.makeChamfer(1, [next(e for e in stock.Edges if e.BoundBox.ZLength < 1e-7)]), "наклонная грань"),
        ("undercut", stock.cut([Part.makeCylinder(5,15,V(20,20,0)), Part.makeCylinder(3,5,V(20,20,15))]), "поднутрение"),
        ("side-open", stock.cut(Part.makeBox(14,15,4,V(0,12,16))), "Наружный контур"),
        ("hidden", stock.cut(Part.makeCylinder(3,4,V(18,30,4))), "закрытая полость"),
    ]
    for name, shape, reason in shapes:
        g2, rep = examine(step(shape, path/f"{name}.step"), path/name)
        assert g2["status"] == "geometry_unresolved" and reason in g2["reason"], g2
        assert rep["sheet"]["fields"]["sheets"] == "1"
        assert "РАЗМЕРЫ НЕ ПОДТВЕРЖДЕНЫ" in pdftotext(path / name / "drawing.pdf")
        print(f"PASS: неподдерживаемая геометрия {name} не объявляется полной.")

    grid = Part.makeBox(105, 78, 16)
    holes = [Part.makeCylinder(2 + (column % 2) * .75, 16, V(12 + column * 15, 15 + row * 22, 0))
             for row in range(3) for column in range(6)]
    patterned, pattern_doc = examine(step(grid.cut(holes), path / "grid.step"), path / "grid")
    assert patterned["status"] == "verified_geometry", patterned
    assert len(patterned["features"]) == 18 and all(r["through_bottom"] for r in patterned["features"])
    assert patterned["drawing_marks"] == {"labeled_positions": False, "position_count":18}
    assert pattern_doc["sheet"]["fields"]["sheets"] == "3"
    pg = pdftotext(path / "grid/drawing.pdf").split("\f")
    assert "P15.1" in pg[1] and "P16.1" not in pg[1] and all(f"P{n}.1" in pg[2] for n in (16,17,18))
    print("PASS: 18 отверстий, таблица продолжена на следующий лист без потери размеров.")

    for name, req in [("hash", {**d,"step_sha256":"0"*64}),
                      ("target", {**d,"requirements":[{"target":"P99.1","text":"H7"}]})]:
        bad = path / f"bad-{name}"
        try:
            make(complex_step, bad, declared=req, prismatic=True)
        except ValueError:
            assert not bad.exists()
        else:
            raise AssertionError(f"Должен быть отказ: {name}")
        print(f"PASS: требования не нанесены при неверной привязке {name}.")

if len(sys.argv) > 2:
    destination = Path(sys.argv[2]).resolve()
    destination.mkdir()
    main(destination)
else:
    with tempfile.TemporaryDirectory(prefix="spurv-prismatic-") as tmp:
        main(Path(tmp))
