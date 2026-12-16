"""Ограниченная проверка наладки режущего метчика, не выпуск КД."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


FIELDS = ("thread_min_mm", "full_to_front_max_mm", "front_min_mm",
          "front_max_mm", "cone_start_min_mm", "cone_height_min_mm",
          "cone_radius_min_mm", "axial_clearance_mm", "nose_envelope")


def number(x):
    if type(x) not in (int, float, str):
        raise ValueError("Ожидается числовой предел в мм.")
    return Fraction(str(x))


def audit(data):
    if not isinstance(data, dict):
        raise ValueError("Ожидается объект JSON.")
    if data.get("scope") != "coaxial_cutting_tap_straight_cone":
        return {"result": "not_verified", "missing": ["supported_scope"],
                "manufacturing_release_allowed": False}
    missing = [k for k in FIELDS if data.get(k) is None]
    chips = data.get("chip_evacuation")
    if chips not in (None, "confirmed", "inadequate"):
        raise ValueError("Неизвестный статус отвода стружки.")
    if missing:
        return {"result": "not_verified", "missing": missing,
                "manufacturing_release_allowed": False}
    thread, offset, low, high, start, height, radius, clearance = (
        number(data[k]) for k in FIELDS[:-1])
    if not (0 < thread and 0 <= offset and 0 < low <= high
            and min(start, height, radius, clearance) > 0):
        raise ValueError("Некорректные предельные размеры или ход.")
    envelope = data["nose_envelope"]
    if not isinstance(envelope, list) or not envelope:
        raise ValueError("Нужна огибающая носика, а не только длина захода.")
    spans = []
    for span in envelope:
        if not isinstance(span, list) or len(span) != 2:
            raise ValueError("Элемент огибающей: [отступ от торца, радиус].")
        back, r = map(number, span)
        if back < 0 or r < 0:
            raise ValueError("Отступ и радиус не могут быть отрицательными.")
        spans.append((back, r))
    if not any(back == 0 for back, _ in spans):
        raise ValueError("Огибающая должна включать передний конец.")
    full_margin = low - offset - thread
    margins = [start + height * (1 - r / radius) - (high - back) - clearance
               for back, r in spans if r < radius]
    radial_block = any(r >= radius and high >= back for back, r in spans)
    if not margins and not radial_block:
        raise ValueError("Огибающая не описывает проверяемый носик.")
    margin = min(margins) if margins and not radial_block else None
    issues = []
    if full_margin < 0:
        issues.append("full_thread_not_reached")
    if radial_block or margin is not None and margin < 0:
        issues.append("clearance_not_guaranteed")
    if chips == "inadequate":
        issues.append("chip_evacuation_inadequate")
    status = ("setup_not_supported" if issues else
              "checks_passed" if chips == "confirmed" else "not_verified")
    return {"result": status, "issues": issues,
            "missing": ["chip_evacuation"] if chips is None else [],
            "full_thread_margin_mm": float(full_margin),
            "bottom_margin_mm": None if margin is None else float(margin),
            "manufacturing_release_allowed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.input.read_text(encoding="utf-8")))
    except (ValueError, OSError, ZeroDivisionError) as error:
        parser.exit(2, f"Ошибка исходных данных: {error}\n")
    print(json.dumps(result, ensure_ascii=False))
    return {"checks_passed": 0, "setup_not_supported": 1, "not_verified": 2}[result["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
