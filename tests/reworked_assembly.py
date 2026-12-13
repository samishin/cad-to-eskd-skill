"""Положительный и отрицательные входы для одной и той же чистовой расточки."""

from hashlib import sha256
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), sys.argv[1]]
import FreeCAD
import Part
from reworked_assembly import check

v = FreeCAD.Vector
base = Part.makeBox(150, 80, 12, v(0, -40, 0))
# Пересечение тел только для получения 1 B-Rep; сварные швы не моделируются.
blank = base.fuse(Part.makeBox(12, 48, 59, v(18, -24, 11))).fuse(
    Part.makeBox(12, 48, 59, v(120, -24, 11))).removeSplitter()

def drill(body, x, y, radius):
    return body.cut(Part.makeCylinder(radius, 14, v(x - 1, y, 42), v(1, 0, 0)))

with tempfile.TemporaryDirectory() as temp:
    def replay(name, shape):
        path = Path(temp, name + ".step")
        shape.exportStep(str(path))
        reread = Part.read(str(path))
        assert reread.isValid() and len(reread.Solids) == 1
        return path

    def early(name, left, right):
        return replay(name, drill(drill(blank, 18, left, 14.4), 120, right, 14.4))

    good = early("welded-good", -.36, .36)
    eccentric = early("welded-eccentric", -.36, .72)
    shared = early("two-fit-separately-but-not-together", -.62, .62)
    edge = early("zero-cleanup", -.36, .60)
    finite_shift = early("shift-might-help", -.36, .61)
    final_shape = drill(drill(blank, 18, 0, 15), 120, 0, 15)
    final = replay("finished", final_shape)
    shifted = replay("finished-new-axis", drill(drill(blank, 18, 0, 15), 120, .02, 15))
    extra = replay("finished-removed-outside", final_shape.cut(Part.makeBox(3, 5, 6, v(60, -40, 0))))
    added = replay("finished-added-outside", final_shape.fuse(Part.makeBox(3, 5, 2, v(60, -40, 11))))
    no_pilot = replay("no-pilot", blank)

    def digest(p):
        return sha256(p.read_bytes()).hexdigest()

    contract = dict(blank_kind="assembly_unit", stages=("as_welded_with_pilots", "finish_bored_without_added_parts"),
                    common_frame_verified=True, blank_designation="TEST.0100", revision="R1", drawing_designation="TEST.0200")
    doc = dict(drawing=("TEST.0200", "СБ", "R1"), assembly_rows=(("TEST.0100", 1),),
               surfaces=(("left_bore", "основная", "Ø30 H7", 1.6), ("right_bore", "основная", "Ø30 H7", 1.6)),
               unchanged_outline="тонкая", shared_axis_yz_mm=(0, 42), pilot_is_repeated_operation=False)

    def audit(p=good, f=final, c=None, d=None):
        hashes = (digest(p), digest(f))
        return check(p, f, contract | {"step_sha256": hashes} | (c or {}), doc if d is None else d)

    result = audit()
    assert result["status"] == "passed" and result["nominal_reserves_mm"] == (.24, .24), result
    assert max(result["unsupported_material_mm3"]) < 1e-6 and result["bilateral_delta_mm3"] < 1e-6
    bad = audit(p=eccentric)
    assert bad["status"] == "mismatch" and bad["nominal_reserves_mm"] == (.24, -.12), bad
    assert bad["best_shared_axis_y_mm"] == .10 and bad["best_reserve_mm"] == -.0095
    assert bad["unsupported_material_mm3"][0] < 1e-6 < bad["unsupported_material_mm3"][1]
    pair = audit(p=shared)
    assert pair["status"] == "mismatch" and pair["best_shared_axis_y_mm"] == 0
    assert pair["best_reserve_mm"] == -.0095 and min(pair["unsupported_material_mm3"]) > 1e-6
    # В зоне касания геометрическая разность может быть нулевой; зачистка всё равно не доказана.
    assert audit(p=edge)["status"] == "mismatch"
    shift = audit(p=finite_shift)
    assert shift["status"] == "mismatch" and shift["best_reserve_mm"] > 0
    for p, f in ((final, final), (no_pilot, final), (good, shifted), (good, extra), (good, added)):
        assert audit(p=p, f=f)["status"] == "mismatch", (p, f, audit(p=p, f=f))
    for mutation in (
        {"drawing": ("TEST.0200", "деталь", "R1")},
        {"drawing": ("TEST.0200", "СБ", "R0")},
        {"assembly_rows": (("основание", 1), ("проушина", 2))},
        {"assembly_rows": doc["assembly_rows"] + (("вставка", 1),)},
        {"unchanged_outline": "основная"},
        {"surfaces": (doc["surfaces"][0], ("right_bore", "тонкая", "Ø30 H7", 1.6))},
        {"surfaces": (doc["surfaces"][0], ("right_bore", "основная", "Ø30 H7", 3.2))},
        {"shared_axis_yz_mm": (.01, 42)},
        {"pilot_is_repeated_operation": True},
    ):
        assert audit(d=doc | mutation)["status"] == "mismatch", mutation
    for mutation in ({"blank_kind": "part"}, {"stages": None}, {"common_frame_verified": False},
                     {"revision": None}, {"step_sha256": (digest(eccentric), digest(final))}):
        assert audit(c=mutation)["status"] == "unverified", mutation
    assert audit(d=doc | {"surfaces": None})["status"] == "unverified"
    assert all(not x["manufacturing_release_allowed"] for x in (result, bad, pair, shift))
    print("10.2: 1 соответствие, 6 непроверенных и 18 несовпадений; обе стадии STEP переимпортированы.")
    print("Добавленный материал по зонам плохого входа, мм³:", bad["unsupported_material_mm3"])
