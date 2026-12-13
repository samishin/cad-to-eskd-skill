"""Сверка повторно импортированных STEP двух плит и записей, привязанных к СБ."""

from fractions import Fraction
from hashlib import sha256
from math import pi
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), sys.argv[1]]
import FreeCAD
import Part
from assembly_hole_stage import check

v = FreeCAD.Vector
stage = "in_assembly_without_pilot"
feature, document = "PIN-01", "TEST-01 СБ"
expected = dict(feature=feature, document=document, components=("L", "U"),
                diameter_nominal_mm=8, diameter_limits_mm=(8, 8.015), xy_mm=(20, 15), quantity=1, ra_um=1.6,
                target="Общая цилиндрическая стенка")
rows = [{**expected, "depicted": True}]
parts = {k: {"depicted": False, "technical_note": False} for k in ("L", "U")}
operations = [dict(feature=feature, document=document, stage="assembly")]
tool = Part.makeCylinder(4, 22, v(20, 15, -1))
blank = {"L": Part.makeBox(60, 40, 12), "U": Part.makeBox(50, 35, 8, v(0, 0, 12))}

with tempfile.TemporaryDirectory() as tmp:
    def replay(name, bodies):
        path = Path(tmp) / (name + ".step")
        shape = Part.Compound(bodies) if len(bodies) > 1 else bodies[0]
        shape.exportStep(str(path))
        reread = Part.read(str(path))
        assert reread.isValid() and len(reread.Solids) == len(bodies)
        return reread.Solids, sha256(path.read_bytes()).hexdigest()

    early = {k: replay(k, [b])[0][0] for k, b in blank.items()}
    for key, body in early.items():
        assert abs(body.Volume - blank[key].Volume) < 1e-6
        assert not any(isinstance(f.Surface, Part.Cylinder) for f in body.Faces)
    final, final_hash = replay("assembly", [blank[k].cut(tool) for k in ("U", "L")])

    def by_height(bodies):
        return {"L" if s.BoundBox.ZMin < 1 else "U": s for s in bodies}

    late = by_height(final)
    for k, height in (("L", 12), ("U", 8)):
        walls = [f for f in late[k].Faces if isinstance(f.Surface, Part.Cylinder)]
        assert len(walls) == 1 and abs(walls[0].Surface.Radius - 4) < 1e-8
        assert abs(walls[0].BoundBox.ZLength - height) < 1e-8
        assert abs(early[k].Volume - late[k].Volume - 16 * pi * height) < 1e-6

    def audit(**kwargs):
        contract = dict(stage=stage, pilot_present=False, expected=expected, parts=parts,
                        assembly_rows=rows, operations=operations, before=early, after=late,
                        tool=tool)
        return check(**(contract | kwargs))["status"]

    assert audit() == "passed"
    for err in ({"pilot_present": None}, {"pilot_present": True}, {"stage": None},
                {"stage": "joint_before_assembly"}, {"before": {"L": early["L"]}},
                {"parts": parts | {"U": {"depicted": False}}},
                {"expected": expected | {"diameter_nominal_mm": None}}):
        assert audit(**err) == "unverified", err

    misplaced = Part.makeCylinder(4, 22, v(20.02, 15, -1))
    shifted, shifted_hash = replay("shifted", [blank["L"].cut(tool), blank["U"].cut(misplaced)])
    assert shifted_hash != final_hash
    pilot = Part.makeCylinder(2, 14, v(20, 15, -1))
    drilled_l = replay("pilot_L", [blank["L"].cut(pilot)])[0][0]
    assert abs(drilled_l.cut(tool).Volume - late["L"].Volume) < 1e-6
    for err in ({"before": late}, {"before": early | {"L": drilled_l}}, {"after": early}, {"after": by_height(shifted)},
                {"tool": misplaced}, {"operations": operations + operations}, {"operations": []},
                {"assembly_rows": []}, {"assembly_rows": rows + rows},
                {"assembly_rows": [rows[0] | {"target": "Другой цилиндр"}]},
                {"assembly_rows": [rows[0] | {"xy_mm": (21, 15)}]},
                {"assembly_rows": [rows[0] | {"ra_um": None}]},
                {"assembly_rows": [rows[0] | {"diameter_limits_mm": None}]},
                {"assembly_rows": [rows[0] | {"quantity": 2}]},
                {"assembly_rows": [rows[0] | {"depicted": False}]},
                {"parts": parts | {"U": parts["U"] | {"depicted": True}}},
                {"parts": parts | {"L": parts["L"] | {"technical_note": True}}}):
        assert audit(**err) == "mismatch", err

# Радиальный запас строго нормального жёсткого штифта при общем положении оси.
assert [Fraction(15 - delta, 2) for delta in (0, 10, 15, 20)] == [
    Fraction(15, 2), Fraction(5, 2), 0, Fraction(-5, 2),
]
print("10.1.5: 1 соответствие, 7 непроверенных и 17 несовпадений; STEP проверены повторным импортом.")
