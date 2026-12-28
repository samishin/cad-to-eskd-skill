"""Проверить числовые требования в конечных PDF трёх векторных профилей."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from drawing_numbers import number_text


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freecad-lib", type=Path, required=True)
    cli.add_argument("--cad-python", default="/usr/bin/python3")
    args = cli.parse_args()
    for value, expected in ((1e-6, "0,000001"), (0.123456, "0,123456"),
                            (-1e-7, "-0,0000001"), (20.0, "20"), (-0.0, "0")):
        assert number_text(value) == expected, (value, number_text(value))
    for value in (float("nan"), float("inf"), True, "0.01"):
        try:
            number_text(value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Принято некорректное число: {value!r}")

    cases = (
        ("flange", "flange", "flange.step", "run_flange.py", "bore", "roughness_um", "bore_ra"),
        ("pocket", "pocket", "pocket.step", "pocket_sheet.py", "floor_radius", "roughness_um", "floor_ra"),
        ("slots", "slots/seat", "plate.step", "slot_sheet.py", "depth", "slot_roughness_ra_um", "P3"),
    )
    with tempfile.TemporaryDirectory(prefix="spurv-precision-") as temporary:
        work = Path(temporary)
        for name, folder, step_name, script, tolerance, roughness, surface in cases:
            source = ROOT / "examples" / folder
            data = json.loads((source / "requirements.json").read_text(encoding="utf-8"))
            # Числа задают только испытание записи. Это не рекомендации
            # по допускам, достижимой точности или чистоте поверхности.
            data["source"] = "Учебный тест десятичной записи, ревизия Б"
            data["tolerances_mm"][tolerance] = 0.123456
            data[roughness][surface] = 0.000001
            requirements = work / (name + ".json")
            requirements.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            output = work / name
            command = [sys.executable, str(ROOT / "scripts" / script), str(source / step_name),
                       str(requirements), str(output), "--freecad-lib", str(args.freecad_lib)]
            if name != "slots":
                command += ["--cad-python", args.cad_python]
            run = subprocess.run(command, capture_output=True, text=True, timeout=90)
            assert run.returncode == 0, f"{name}: {run.stdout}\n{run.stderr}"
            with fitz.open(output / "drawing.pdf") as pdf:
                assert len(pdf) == 1
                text = pdf[0].get_text()
            # Ожидания получают из исходных тестовых чисел, независимо
            # от форматировщика и метаданных проверки генератора.
            tolerances = [Decimal(x.replace(",", "."))
                          for x in re.findall(r"±\s*([0-9]+(?:,[0-9]+)?)", text)]
            finishes = [Decimal(x.replace(",", "."))
                        for x in re.findall(r"Ra\s*([0-9]+(?:,[0-9]+)?)", text)]
            assert Decimal("0.123456") in tolerances, (name, tolerances)
            assert Decimal("0.000001") in finishes, (name, finishes)
            assert Decimal(0) not in tolerances and Decimal(0) not in finishes, name
            assert json.loads(run.stdout)["release_allowed"] is False
            print(f"PASS: {name}: конечный PDF сохранил допуск 0,123456 и Ra 0,000001.")
    print("PASS: три профиля проверены; значения не округлены и не превращены в ноль.")


if __name__ == "__main__":
    main()
