"""Настоящее повторное чтение двух синтетических STEP и проверка штатного CLI."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from export_state import digest, read_pair

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--freecad-lib", type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(args.freecad_lib))
import FreeCAD
import Part

with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    doc = folder / "test-spec.txt"
    doc.write_text("Фиктивный эталон: Ø40.000 +0.040/0.000", encoding="utf-8")
    measured = []
    step_files = []
    for value in ("40.000", "40.020"):
        step = folder / (value + ".step")
        Part.makeCylinder(float(value) / 2, 20).exportStep(str(step))
        shape = Part.read(str(step))
        assert shape.isValid() and len(shape.Solids) == 1
        sizes = [Decimal(f"{2 * face.Surface.Radius:.3f}") for face in shape.Faces
                 if isinstance(face.Surface, Part.Cylinder)]
        assert sizes == [Decimal(value)]
        measured.append(sizes[0])
        step_files.append(step)
    nominal, midpoint = step_files
    limit = Decimal("40.040")
    assert measured[0] < measured[1] < limit
    assert (measured[0] + limit) / 2 == measured[1]
    manifest = folder / "manifest.json"
    dest = folder / "out"
    pair = dict(part="FIX-1", revision="A", execution="00", variant="base")

    def check(step, state, message=None, *, over=None):
        data = {"schema": 1, "export_evidence": "test fixture; explicit declaration",
                "drawing": dict(pair, sha256=digest(doc)),
                "step": dict(pair, sha256=digest(step), state=state)}
        data["step"].update(over or {})
        manifest.write_text(json.dumps(data), encoding="utf-8")
        if message is None:
            assert read_pair(manifest, step, doc) == "declared_nominal_pair"
            return
        proc = subprocess.run([sys.executable, str(root / "scripts/run_freecad.py"), str(step),
                               str(dest), "--freecad-lib", str(args.freecad_lib), "--pair-manifest",
                               str(manifest), "--reference-drawing", str(doc)],
                              capture_output=True, text=True, timeout=30)
        assert proc.returncode == 3 and message in proc.stderr and not dest.exists(), proc.stderr

    check(nominal, "nominal")
    check(midpoint, "midpoint", "пересчитан")
    check(midpoint, "unknown", "не подтверждено")
    check(nominal, "nominal", "полю execution", over={"execution": "01"})
    check(nominal, "nominal", "полю variant", over={"variant": "alternate"})
    check(nominal, "nominal", "полю revision", over={"revision": "B"})
    check(midpoint, "nominal", "SHA-256", over={"sha256": digest(nominal)})
    # A self-consistent false declaration is NOT detected by hash/metadata alone.
    check(midpoint, "nominal")
    assert measured[1] != measured[0]
    print(json.dumps({"freecad": ".".join(FreeCAD.Version()[:3]),
                      "step_diameters_mm": list(map(str, measured)),
                      "independent_reference_nominal_mm": "40.000",
                      "upper_limit_mm": "40.040", "runner_rejections": 6,
                      "false_nominal_declaration_needs_independent_dimension_check": True,
                      "native_kompas_tested": False, "production_approved": False},
                     ensure_ascii=False, indent=2))
