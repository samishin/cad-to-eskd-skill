"""Два одинаковых хода и средний шаг не обнаруживают смещение второго захода."""

from copy import deepcopy
from math import atan2, cos, pi, sin
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from multistart_thread import parse
from thread_pitch_compensation import NOMINAL_UM, THREAD, verify


REQ = {"designation": "учебная проба Tr", "revision": "A", "requirement_ref": "ТТ-3",
       "thread": THREAD, "engagement_length_um": 24_000, "separate_control": True}
REG = {"registration_ref": "одна осевая полуплоскость",
       "flank_ref": "одноимённая боковая сторона", "window_ref": "назначенное окно 24 мм"}


def record(delta, *, offset=0, error=2):
    return {"designation": REQ["designation"], "revision": "A", "requirement_ref": "ТТ-3",
            "model": "synthetic_constant_offset_ideal_30deg", "linear_unit": "um",
            "nominal_positions_um": list(NOMINAL_UM), "span_error_bound_um": error, **REG,
            "starts": [{"start": i + 1, **REG, "z_um": [offset + x + (delta if i else 0)
                                                       for x in NOMINAL_UM[i::2]]}
                       for i in range(2)]}


def run(fc_lib):
    for delta, status in ((20, "within"), (28, "inconclusive"), (40, "outside"), (-40, "outside")):
        result = verify(REQ, record(delta))
        assert result["status"] == status, result
        assert result["intervals_um"] == [4000 + delta, 4000 - delta] * 3
        assert result["mean_pitch_um"] == 4000 and result["span_um"] == abs(delta)
        assert not result["release_allowed"] and not result["physical_fit_verified"]
    assert verify(REQ, record(40, offset=123)) == verify(REQ, record(40))
    assert verify(REQ, record(26, error=0))["status"] == "within"
    assert verify(REQ, record(27, error=0))["status"] == "outside"
    assert verify(REQ, record(40))["diametral_limit_um"] == 100.5
    assert verify({**REQ, "separate_control": False}, {})["status"] == "not_requested"
    for change in ({"separate_control": None}, {"engagement_length_um": 56_000},
                   {"thread": parse("Tr20×8(P2) LH–8e", role="external")}, {"requirement_ref": ""}):
        assert verify({**REQ, **change}, record(20))["status"] == "not_established"
    for change in ({"linear_unit": "mm"}, {"requirement_ref": "ТТ другой редакции"},
                   {"revision": "B"}, {"span_error_bound_um": -1},
                   {"nominal_positions_um": list(range(0, 56_001, 4_000))}):
        assert verify(REQ, {**record(20), **change})["status"] == "not_established"
    for key in ("registration_ref", "flank_ref", "window_ref"):
        changed = deepcopy(record(40))
        changed["starts"][1][key] = "отдельная база"
        assert verify(REQ, changed)["status"] == "not_established"
    changed = record(40)
    changed["starts"][1]["z_um"].pop()
    assert verify(REQ, changed)["status"] == "not_established"
    changed = record(40)
    changed["starts"][1]["z_um"][1] += 5
    assert verify(REQ, changed)["status"] == "not_established"

    # Независимый оракул повторного импорта STEP: винтовые кривые без твёрдого тела.
    sys.path.insert(0, fc_lib)
    import FreeCAD as App
    import Part

    with tempfile.TemporaryDirectory() as tmp:
        for delta, expected in ((0, "within"), (40, "outside")):
            curves = []
            for rotation in (12, 12 + 180 + delta * 360 / 8000):
                wire = Part.makeHelix(8, 32, 9, 0, True)
                wire.rotate(App.Vector(), App.Vector(0, 0, 1), rotation)
                curves.append(wire)
            path = str(Path(tmp) / f"tr-{delta}.step")
            Part.Compound(curves).exportStep(path)
            reopened = Part.read(path)
            assert not reopened.Solids and len(reopened.Edges) == 2
            azimuths = []
            for edge in reopened.Edges:
                points = sorted(edge.discretize(Number=257), key=lambda x: x.z)
                angles = [atan2(p.y, p.x) for p in points]
                total = sum((b - a + pi) % (2 * pi) - pi for a, b in zip(angles, angles[1:]))
                assert abs((points[-1].z - points[0].z) * 2 * pi / total + 8) < .005
                azimuths.append(angles[0])
            first, second = sorted(azimuths, key=lambda a: a % (2 * pi))
            theta = second - first
            separation = atan2(sin(theta), cos(theta)) % (2 * pi)
            reimported_delta = round((separation - pi) * 8000 / (2 * pi))
            assert reimported_delta == delta
            assert verify(REQ, record(reimported_delta))["status"] == expected
    print("PASS: Tr, раздельный контроль §4.4, интервалы и две геометрические пробы STEP.")


if __name__ == "__main__":
    run(sys.argv[1])
