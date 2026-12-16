"""Проверка CLI: вершина конуса не описывает проход всего носика."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LONG = {
    "scope": "coaxial_cutting_tap_straight_cone",
    "thread_min_mm": "18.10", "full_to_front_max_mm": "3.75",
    "front_min_mm": "21.85", "front_max_mm": "22.50",
    "cone_start_min_mm": "21.90", "cone_height_min_mm": "2.55",
    "cone_radius_min_mm": "4.25", "axial_clearance_mm": "0.25",
    "nose_envelope": [[0, "3.50"]], "chip_evacuation": "confirmed",
}
SHORT = dict(LONG, full_to_front_max_mm="2.25", front_min_mm="20.35", front_max_mm="21.00")


def run(base, **changes):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "setup.json"
        path.write_text(json.dumps(dict(base, **changes)), encoding="utf-8")
        p = subprocess.run([sys.executable, str(ROOT / "scripts/blind_tap_clearance.py"), str(path)],
                           check=False, capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout) if p.stdout else p.stderr


code, out = run(LONG)
assert code == 1 and out["bottom_margin_mm"] == -0.4 and out["full_thread_margin_mm"] == 0
assert out["issues"] == ["clearance_not_guaranteed"]
assert not out["manufacturing_release_allowed"]
# Независимая обратная формула: какой радиус останется на требуемой глубине.
apex = Fraction("24.45")
depth = Fraction("22.75")
allowed_radius = (apex - depth) * Fraction("4.25") / Fraction("2.55")
assert apex - depth == Fraction("1.70") and allowed_radius < Fraction("3.50")
code, out = run(SHORT)
assert code == 0 and out["bottom_margin_mm"] == 1.1 and not out["manufacturing_release_allowed"]
code, out = run(LONG, nose_envelope=[[0, "0.50"]])
assert code == 0 and out["bottom_margin_mm"] == 1.4
code, out = run(SHORT, front_min_mm="20.30")
assert code == 1 and out["full_thread_margin_mm"] == -0.05 and out["issues"] == ["full_thread_not_reached"]
code, out = run(SHORT, chip_evacuation=None)
assert code == 2 and out["result"] == "not_verified" and out["missing"] == ["chip_evacuation"]
code, out = run(SHORT, chip_evacuation="inadequate")
assert code == 1 and out["issues"] == ["chip_evacuation_inadequate"]
assert run(SHORT, nose_envelope=None)[1]["missing"] == ["nose_envelope"]
assert run(SHORT, scope="forming_tap")[1]["result"] == "not_verified"
assert run(LONG, nose_envelope=[[0, "0.50"], ["0.10", "4.00"]])[1]["bottom_margin_mm"] == -0.6
assert run(SHORT, nose_envelope=[[0, "4.25"]])[1]["issues"] == ["clearance_not_guaranteed"]
assert run(SHORT, front_min_mm="23")[0] == 2
assert run(SHORT, nose_envelope=[[1, "3.5"]])[0] == 2
print("PASS: 12 проверок CLI: ход, огибающая, зазор, отвод и незаданные входы.")
